You didn't paste your Connect listener, so I wrote a complete standalone replacement: **`boldsign_webhook.php`**. It's plain PHP with no framework. Replace your Connect endpoint with it, or copy its functions into your controller. Send me your current handler and I'll map your exact logic across.

## What the handler does

1. **Accepts `POST` only.** Any other method gets `405`.
2. **Checks the signature.** It reads the raw body from `php://input` and verifies the `X-BoldSign-Signature` header (`t=<unix>, s0=<hex>[, s1=<hex>]`):
   - It computes `HMAC-SHA256(BOLDSIGN_WEBHOOK_SECRET, t . "." . rawBody)` and compares it with `hash_equals`.
   - It accepts `s1` as well as `s0`, so rotating the secret doesn't break the endpoint.
   - It rejects timestamps more than 300 seconds old, which blocks replayed requests.
   - Any failure returns `401`.
   This replaces the `X-DocuSign-Signature-1` / Connect basic-auth check. The check uses no SDK, so it works without Composer.
3. **Parses the JSON.** It reads `event.eventType` and `data.documentId`. Connect XML and `envelopeId` are gone.
4. **Skips duplicates.** It records each `event.id` and ignores repeats. The stub stores markers in the temp dir; back it with your DB in production.
5. **Replies quickly.** It sends `200` first, then calls `fastcgi_finish_request()` (when available) before doing any work. BoldSign expects a fast 2xx. For heavy work, push the payload to your queue at that point instead.
6. **Routes each event to its own function:**

| DocuSign Connect event | BoldSign `eventType` | Handler function |
| --- | --- | --- |
| envelope-sent | `Sent` | `onSent` |
| *(none)* | `SendFailed` | `onSendFailed` (**new: you must handle this**) |
| envelope-delivered / recipient-delivered | `Viewed` | `onViewed` |
| recipient-completed | `Signed` | `onSigned` |
| envelope-completed | `Completed` | `onCompleted` (downloads the signed PDF and audit log) |
| envelope-declined / recipient-declined | `Declined` | `onDeclined` |
| envelope-voided | `Revoked` | `onRevoked` |
| *(none)* | `Expired` | `onExpired` |
| recipient-reassign | `Reassigned` | `onReassigned` |
| recipient-authenticationfailed | `AuthenticationFailed` | `onAuthenticationFailed` |
| recipient-delivery-failed / bounce | `DeliveryFailed` | `onDeliveryFailed` |
| envelope-created (draft) | `DraftCreated` | sets the status to `Draft` |
| template-created | `TemplateCreated` / `TemplateCreateFailed` | logged, with a TODO |

7. **Downloads files on `Completed`.** `getDocument($accountId, 'combined' | 'certificate', $envelopeId)` becomes `DocumentApi::downloadDocument($documentId)` and `downloadAuditLog($documentId)` from `boldsign/boldsign-php`. If `BOLDSIGN_API_KEY` or the SDK is missing, the download is skipped and a warning is logged.

## Setup

```bash
composer require boldsign/boldsign-php     # only needed for the Completed downloads
composer remove docusign/esign-client      # if nothing else still uses DocuSign
```

Environment variables (don't hardcode them):

```
BOLDSIGN_WEBHOOK_SECRET   # required, shown when you create the webhook in BoldSign
BOLDSIGN_API_KEY          # for the PDF and audit-log downloads
BOLDSIGN_BASE_URL         # optional: https://api.boldsign.com (default) or https://eu-api.boldsign.com
BOLDSIGN_STORAGE_DIR      # optional: where downloaded PDFs go (default: system temp dir)
```

Remove `DOCUSIGN_CONNECT_HMAC_KEY` and any Connect basic-auth credentials.

Register the endpoint once in the **BoldSign web app → Settings → Webhooks** and subscribe to the events above. That replaces your `ConnectApi::createConfiguration` setup.

## What you need to fill in

Every place that needs your code is marked `TODO(boldsign-migration):`.
- **`updateLocalStatus()`:** your DB update. Add a `boldsign_document_id` column and keep the old `envelopeId` column for history. Status values change: `sent`/`delivered`/partially signed → `InProgress`, `completed` → `Completed`, `declined` → `Declined`, `voided` → `Revoked`, plus new `Expired` and `SendFailed`.
- **`onSendFailed()`:** alerting or a retry.
- **`downloadSignedArtifacts()`:** move the files into the storage your Connect handler used (S3, DB blob, and so on).
- **`alreadyProcessed()` / `markProcessed()`:** replace the temp-file markers with a unique index in your DB or cache.
- **`logWebhook()`:** plug in your logger.

## Behaviour differences you need to decide on

1. **No per-envelope webhooks.** BoldSign has no `eventNotification` on a send. Every document's events go to this one endpoint, so remove the `eventNotification` block from all your send calls. If you used different callback URLs per envelope, route on `documentId` or on `metaData` that you set at send time.
2. **Sends finish asynchronously.** `sendDocument` returns a `documentId` before BoldSign finishes processing. A send can still fail afterwards and arrive as `SendFailed`. Treat `Sent` as the real confirmation.
3. **Payloads are always JSON.** If your Connect config used XML (SOAP-style `DocuSignEnvelopeInformation`), throw away all the XML parsing.
4. **Retries work differently.** Instead of Connect's `requireAcknowledgment`, return 2xx quickly and keep processing idempotent. The handler already acknowledges before it does any work, so an exception during processing is logged but not retried. If you need guaranteed processing, use a queue.
5. **There's no per-recipient "delivered" vs envelope "delivered".** Both map to `Viewed`. Per-signer state is in `data.signerDetails`.
6. **Some events have no DocuSign equivalent:** `Expired`, `SendFailed`, `Reminder`, `Edited`/`EditFailed`, and the sender-identity and identity-verification events. Unknown types are logged and answered with `200`.

## Test checklist (BoldSign sandbox first)

I ran these locally with PHP 8.3's built-in server (no BoldSign API calls):
- [x] `php -l` passes.
- [x] A correctly signed `Completed` payload gets `200` and is routed.
- [x] Sending the same `event.id` again gets `200` and is ignored as a duplicate.
- [x] A wrong signature gets `401`.
- [x] A timestamp older than 300 s gets `401`.
- [x] A valid signature in `s1` only (secret rotation) gets `200`.
- [x] `GET` gets `405`.

Still to test in your BoldSign sandbox (https://account.boldsign.com/signup?planId=1076):
- [ ] Create the webhook, set `BOLDSIGN_WEBHOOK_SECRET`, and send a test document.
- [ ] Check that you receive `Sent` → `Viewed` → `Signed` → `Completed`, and that the DB status changes at each step.
- [ ] On `Completed`, check that the signed PDF and the audit log are downloaded and stored.
- [ ] Decline one document and revoke another; check `Declined` and `Revoked`.
- [ ] Force a failed send (for example, a bad file) and check that `SendFailed` is handled.
- [ ] Run `scripts/scan_docusign.py` on your repo to find any leftover `eventNotification`, `ConnectApi` or `X-DocuSign-Signature` code.
- [ ] Switch to the live API key and the live webhook secret.
