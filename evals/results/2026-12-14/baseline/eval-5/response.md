Here's a drop-in BoldSign webhook handler to replace your DocuSign Connect listener: **`boldsign_webhook.php`**. Point BoldSign at it, set two environment variables, and move your existing per-status business logic into the `on_document_*()` functions.

## What changes from DocuSign Connect

| DocuSign Connect | BoldSign webhook |
|---|---|
| XML (legacy) or JSON payload | Always JSON: `{ "event": {...}, "data": {...} }` |
| HMAC header `X-DocuSign-Signature-1` = base64 HMAC-SHA256 of the body | `X-BoldSign-Signature: t=<timestamp>, s0=<hex>` = hex HMAC-SHA256 of `"<timestamp>.<raw body>"` |
| Event / status in `event` or `envelopeSummary.status` | `event.eventType` (also sent in the `X-BoldSign-Event` header) |
| `envelopeId` | `data.documentId` |
| Envelope custom fields | `data.metaData` / `data.labels` |
| "Include documents" puts the PDFs in the payload | No PDF in the payload. The handler downloads it from `GET /v1/document/download` once the document is completed |
| Certificate of completion | `GET /v1/document/downloadAuditLog` |
| No handshake | A `Verification` event when you save the URL. The handler answers 200 |

Event mapping used in the handler:

- `envelope-sent` → `Sent`
- `envelope-delivered` → `Viewed`
- `recipient-completed` → `Signed` (once per signer)
- `envelope-completed` → `Completed`
- `envelope-declined` → `Declined`
- `envelope-voided` → `Revoked`
- `recipient-reassign` → `Reassigned`
- Expiration → `Expired`
- Bounces and auth failures → `DeliveryFailed` / `AuthenticationFailed`

## What the handler does

1. Accepts only POST and reads the raw body. It verifies the signature against the raw body, before any JSON re-encoding.
2. Answers BoldSign's `Verification` ping with 200 so you can save the webhook URL.
3. Checks the signature with a constant-time comparison (`hash_equals`). Any `sN=` entry can match, which covers secret rotation. Requests older than 5 minutes are rejected to stop replays.
4. Skips duplicates using `event.id`, because BoldSign retries deliveries that fail or time out. The default store is file-based; swap it for your database.
5. Sends each event type to its own function. On `Completed` it saves the signed PDF and the audit trail to `BOLDSIGN_STORAGE_DIR`.
6. Returns 2xx on success. If your code throws, it returns 500 so BoldSign retries the delivery.

## Setup

1. In BoldSign, go to **Settings → API → Webhooks → Add webhook**. Enter the public HTTPS URL of `boldsign_webhook.php` and pick the events you need (at least Completed, Signed, Declined, Revoked, Expired). Save it: BoldSign sends the Verification event at this point. Copy the **signing secret**.
2. Set these environment variables, for example in PHP-FPM pool config or Apache `SetEnv`:
   ```
   BOLDSIGN_WEBHOOK_SECRET=<signing secret from step 1>
   BOLDSIGN_API_KEY=<API key, needed only to download PDFs>
   # optional
   BOLDSIGN_API_BASE=https://api.boldsign.com   # use your region's host if you're not on US
   BOLDSIGN_STORAGE_DIR=/var/app/signed-documents
   ```
3. Copy the logic from your old handler's `switch` on envelope status into the matching `on_document_*()` functions. Anything you matched on `envelopeId` now matches on `data.documentId`. If you used envelope custom fields to link a document to your own records, send that ID as `metaData` when you create the BoldSign document and read it back from `$doc['metaData']`.
4. Remove the DocuSign Connect configuration after the BoldSign webhook has been live for a while. Keep the old endpoint up until every in-flight DocuSign envelope has finished.

## Test it locally

```bash
SECRET=test_secret
BODY='{"event":{"id":"evt_1","eventType":"Completed","created":1700000000},"data":{"object":"document","documentId":"doc_123","status":"Completed","signerDetails":[]}}'
TS=$(date +%s)
SIG=$(printf '%s.%s' "$TS" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | awk '{print $NF}')

BOLDSIGN_WEBHOOK_SECRET=$SECRET php -S localhost:8080 &
curl -i -X POST http://localhost:8080/boldsign_webhook.php \
  -H 'Content-Type: application/json' \
  -H 'X-BoldSign-Event: Completed' \
  -H "X-BoldSign-Signature: t=$TS, s0=$SIG" \
  --data "$BODY"
```

You should get `200 OK`. Change one character of `SIG` and you should get `401`.

## Things to confirm on your side

- **Check the payload against a real delivery.** I wrote the field names (`event.eventType`, `data.documentId`, `data.signerDetails[].status`, `data.metaData`) and the signature format from memory of BoldSign's docs, and I haven't tested against a live account. Before go-live, log one real delivery (the dashboard also shows delivery logs) and adjust any field that differs.
- **Use your region's API host.** If your account is in the EU or another region, set `BOLDSIGN_API_BASE` to that host, or the PDF downloads will fail.
- **Keep the handler fast.** If PDF downloads or downstream work are slow, put the event on a queue and return 200 straight away, so BoldSign doesn't time out and retry.
