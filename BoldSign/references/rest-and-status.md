# REST endpoints, statuses, limits and configuration

Use this when the app calls the DocuSign REST API directly (no SDK), or to check an SDK call against the HTTP endpoint. BoldSign paths below are the ones the official SDKs call.

## Authentication

| | DocuSign | BoldSign |
| --- | --- | --- |
| Server-to-server | OAuth JWT Grant, `Authorization: Bearer <token>` | API key, `X-API-KEY: <key>` |
| User-delegated | OAuth Authorization Code Grant | OAuth 2.0, `Authorization: Bearer <token>` |
| Account | `/accounts/{accountId}/` in every path | Not in the path |
| Base URL | `https://demo.docusign.net/restapi` (dev), regional prod hosts | `https://api.boldsign.com` (US), `https://eu-api.boldsign.com` (EU) |
| Uploads | Base64 inside JSON | `multipart/form-data` (or `fileUrls`) |

## Endpoint mapping

| Operation | DocuSign (v2.1) | BoldSign |
| --- | --- | --- |
| Send document | `POST /accounts/{id}/envelopes` | `POST /v1/document/send` |
| Send from template | `POST /accounts/{id}/envelopes` with `templateId` | `POST /v1/template/send?templateId={id}` |
| Composite templates | `POST /accounts/{id}/envelopes` with `compositeTemplates` | `POST /v1/template/mergeAndSend` |
| Draft | `POST .../envelopes` with `status: created` | `POST /v1/document/createEmbeddedRequestUrl`, then `POST /v1/document/draftSend?documentId={id}` |
| Status | `GET .../envelopes/{eid}` | `GET /v1/document/properties?documentId={id}` |
| List | `GET .../envelopes` or `listStatusChanges` | `GET /v1/document/list` (also `/teamlist`, `/behalfList`) |
| Download signed PDF | `GET .../envelopes/{eid}/documents/combined` | `GET /v1/document/download?documentId={id}` |
| Certificate / audit | `GET .../envelopes/{eid}/documents/certificate` | `GET /v1/document/downloadAuditLog?documentId={id}` |
| Remind | `PUT .../envelopes/{eid}?resend_envelope=true` | `POST /v1/document/remind?documentId={id}` |
| Void | `PUT .../envelopes/{eid}` with `status: voided` | `POST /v1/document/revoke?documentId={id}` |
| Delete | Purge via `PUT .../envelopes/{eid}` | `DELETE /v1/document/delete?documentId={id}` |
| Change recipient | `PUT .../envelopes/{eid}/recipients` | `PATCH /v1/document/changeRecipient?documentId={id}` |
| Extend expiry | `PUT .../envelopes/{eid}` with `expireAfter` | `PATCH /v1/document/extendExpiry?documentId={id}` |
| Prefill fields | Tab values on create | `PATCH /v1/document/prefillFields?documentId={id}` |
| Embedded signing | `POST .../envelopes/{eid}/views/recipient` | `GET /v1/document/getEmbeddedSignLink?documentId={id}&signerEmail=...` |
| Embedded sending | `POST .../envelopes/{eid}/views/sender` | `POST /v1/document/createEmbeddedRequestUrl` |
| Embedded template send | `POST .../templates/{tid}/views/edit` (sender view on template envelope) | `POST /v1/template/createEmbeddedRequestUrl?templateId={id}` |
| Create template | `POST .../templates` | `POST /v1/template/create` (async) |
| List templates | `GET .../templates` | `GET /v1/template/list` |
| Template details | `GET .../templates/{tid}` | `GET /v1/template/properties?templateId={id}` |
| Send on behalf | JWT `sub` per user | `POST /v1/senderIdentities/create`, then `onBehalfOf` on send |
| Webhook setup | `POST .../connect` | BoldSign web app, Settings, Webhooks |

## Status mapping

| DocuSign envelope status | BoldSign document status | Notes |
| --- | --- | --- |
| `created` | `Draft` | |
| `sent` | `InProgress` | |
| `delivered` | `InProgress` | Track views with the `Viewed` webhook |
| `signed` (partial) | `InProgress` | Track signers with the `Signed` webhook |
| `completed` | `Completed` | |
| `declined` | `Declined` | |
| `voided` | `Revoked` | |
| (none) | `Expired` | |
| (none) | `Scheduled` | Sent with `scheduledSendTime` |

List filters (`listDocuments` `status`): `WaitingForMe`, `WaitingForOthers`, `NeedAttention`, `Completed`, `Declined`, `Revoked`, `Expired`, `Draft`, `Scheduled`.

## Rate limits

| | DocuSign | BoldSign |
| --- | --- | --- |
| Polling | No more than once per 15 minutes per envelope | Use webhooks |
| Hourly limit | Per account plan | Sandbox: 50 requests per hour. Live: 2,000 requests per hour |
| Over the limit | HTTP 429 | HTTP 429 with `Retry-After`; headers `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` |

Retry a 429 after the `Retry-After` value, at most once or twice; do not loop.

### Reading rate-limit headers and errors in each SDK

DocuSign samples often log `X-RateLimit-Remaining` after each call. To keep that logging:

| Language | Headers on a successful call | Headers and status on an error |
| --- | --- | --- |
| Python | `resp = document_api.send_document_with_http_info(send_for_sign=req)`, then `resp.headers`, `resp.status_code`, `resp.data` | `boldsign.ApiException`: `e.status`, `e.body`, `e.headers` |
| Java | `ApiResponse<DocumentCreated> resp = documentApi.sendDocumentWithHttpInfo(req)`, then `resp.getHeaders()`, `resp.getStatusCode()`, `resp.getData()` | `com.boldsign.ApiException`: `e.getCode()`, `e.getResponseBody()`, `e.getResponseHeaders()` |
| PHP | `[$data, $status, $headers] = $documentApi->sendDocumentWithHttpInfo($req)` | `BoldSign\ApiException`: `$e->getCode()`, `$e->getResponseBody()`, `$e->getResponseHeaders()` |
| Node.js | Not available: methods resolve with the body only | `HttpError` (exported from `boldsign`): `err.statusCode`, `err.body`, `err.response.headers` |
| C# | Check the .NET SDK for `...WithHttpInfo` methods (not verified here) | Check the .NET SDK's `ApiException` (not verified here) |

Every API method has the same `...WithHttpInfo` form in Python, Java and PHP. If Node.js code must log rate-limit headers on every call, mark it `TODO(boldsign-migration)`: log them from `HttpError` on failures only.

## Configuration

Remove:

```
DOCUSIGN_INTEGRATION_KEY, DOCUSIGN_USER_ID, DOCUSIGN_ACCOUNT_ID, DOCUSIGN_PRIVATE_KEY (RSA key file),
DOCUSIGN_AUTH_SERVER, DOCUSIGN_BASE_PATH, DOCUSIGN_CONNECT_HMAC_KEY
```

Add:

```
BOLDSIGN_API_KEY          # Settings, API in the BoldSign web app (sandbox and live keys differ)
BOLDSIGN_WEBHOOK_SECRET   # shown when the webhook is created
BOLDSIGN_BASE_URL         # https://api.boldsign.com or https://eu-api.boldsign.com
```

## Migration checklist

1. Create a BoldSign sandbox account and API key.
2. Run `scripts/scan_docusign.py` and save the report.
3. Swap the SDK package and client setup; delete `accountId` and DocuSign OAuth code.
4. Convert each send, template send and embedded flow using the language file.
5. Replace Connect / `eventNotification` with a BoldSign webhook and signature check; handle `SendFailed`.
6. Map stored DocuSign statuses and IDs in your database (keep the old `envelopeId` column for history).
7. Test sequential and parallel signing, in-person signing, embedded signing, templates and downloads in the sandbox.
8. Re-run the scanner: it should report zero DocuSign usages (or only the ones you kept on purpose).
9. Switch to the live API key.
