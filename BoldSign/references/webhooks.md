# Webhooks: DocuSign Connect to BoldSign

## Setup

| DocuSign | BoldSign |
| --- | --- |
| Connect configuration (account level, `ConnectApi.createConfiguration`) | Account-level webhook: BoldSign web app, Settings, Webhooks |
| `eventNotification` on each envelope | No per-document webhook. Use an account-level or app-level webhook and filter by `documentId` or `metaData` |
| HMAC (`X-DocuSign-Signature-1`) or basic auth | HMAC-SHA256 in `X-BoldSign-Signature` (required) |
| XML or JSON payload | Always JSON |
| Retry with `requireAcknowledgment` | Return HTTP 2xx quickly; process asynchronously |

Remove the `EventNotification` / `eventNotification` block from every send and the Connect configuration code. Register the endpoint once in BoldSign and store the webhook secret as `BOLDSIGN_WEBHOOK_SECRET`.

## Payload shape

```json
{
  "event": { "id": "...", "created": 1765432100, "eventType": "Completed", "environment": "Live" },
  "data": { "object": "document", "documentId": "...", "status": "Completed", "signerDetails": [ ... ] },
  "context": { ... }
}
```

Read the event type from `event.eventType` and the document ID from `data.documentId`. `data.object` is `document`, `template`, `senderIdentity` or `identityVerification`.

## Signature check

Header `X-BoldSign-Signature` looks like `t=1765432100, s0=<hex>` (a second `s1` can appear during secret rotation).

1. Split the header on commas into `t`, `s0`, `s1`.
2. Compute `HMAC-SHA256(secret, t + "." + rawBody)` as lowercase hex.
3. Compare with `s0` (or `s1`) using a constant-time compare.
4. Reject if `t` is more than 300 seconds from now.

Always use the raw request body, not re-serialized JSON.

**Use the SDK helper where there is one.** The Python, Java and PHP SDKs ship a `WebhookUtility` that does all four steps (`validate_signature` / `validateSignature`) and parses the payload (`parse_event` / `parseEvent`). In those languages, generate the handler with `WebhookUtility` as shown below. Do not hand-write the HMAC check there: it is easy to get the tolerance, the `s1` rotation signature or the constant-time compare wrong. Write the four steps by hand only in C# and Node.js, which have no helper, or when the app cannot load the BoldSign SDK in the webhook endpoint (say why in a comment).

`validateSignature` returns nothing and **throws** when the request is not valid: catch the exception and answer 401. Python raises `ValueError` for an empty input and `boldsign.webhook_utility.BoldSignSignatureException` for a bad signature. Java and PHP throw `Exception` ("Signature mismatch", or a timestamp error), and PHP throws `InvalidArgumentException` for an empty input.

## Event mapping

| DocuSign event | BoldSign `eventType` | Notes |
| --- | --- | --- |
| envelope-sent | `Sent` | Fires when async processing finishes |
| (none) | `SendFailed` | Handle it: the send failed after `sendDocument` returned |
| envelope-delivered / recipient-delivered | `Viewed` | |
| recipient-completed | `Signed` | One signer finished |
| envelope-completed | `Completed` | All signers finished |
| envelope-declined / recipient-declined | `Declined` | |
| envelope-voided | `Revoked` | |
| (none) | `Expired` | |
| recipient-reassign | `Reassigned` | |
| recipient-authenticationfailed | `AuthenticationFailed` | |
| recipient-delivery-failed / bounce | `DeliveryFailed` | |
| envelope-created (draft) | `DraftCreated` | |
| template-created | `TemplateCreated` / `TemplateCreateFailed` | Template creation is async |
| (none) | `SenderIdentityVerified`, `SenderIdentityDenied`, `SenderIdentityRevoked` | On-behalf-of lifecycle |
| (none) | `IdentityVerificationSucceeded` / `IdentityVerificationFailed` | ID verification |
| (none) | `Reminder`, `Edited`, `EditFailed` | |

## Handlers

### C# (ASP.NET Core)

```csharp
[HttpPost("webhooks/boldsign")]
public async Task<IActionResult> BoldSignWebhook()
{
    using var reader = new StreamReader(Request.Body);
    var body = await reader.ReadToEndAsync();
    var header = Request.Headers["X-BoldSign-Signature"].ToString();
    var secret = _config["BoldSign:WebhookSecret"];

    var parts = header.Split(',').Select(p => p.Trim().Split('=', 2))
        .Where(kv => kv.Length == 2).ToLookup(kv => kv[0], kv => kv[1]);
    var t = parts["t"].FirstOrDefault();
    if (t == null) return Unauthorized();

    using var hmac = new HMACSHA256(Encoding.UTF8.GetBytes(secret));
    var expected = Convert.ToHexString(hmac.ComputeHash(Encoding.UTF8.GetBytes($"{t}.{body}"))).ToLowerInvariant();
    var ok = parts["s0"].Concat(parts["s1"]).Any(sig =>
        CryptographicOperations.FixedTimeEquals(Encoding.UTF8.GetBytes(sig.ToLowerInvariant()), Encoding.UTF8.GetBytes(expected)));
    if (!ok || Math.Abs(DateTimeOffset.UtcNow.ToUnixTimeSeconds() - long.Parse(t)) > 300) return Unauthorized();

    using var doc = JsonDocument.Parse(body);
    var eventType = doc.RootElement.GetProperty("event").GetProperty("eventType").GetString();
    var documentId = doc.RootElement.GetProperty("data").TryGetProperty("documentId", out var id) ? id.GetString() : null;
    // switch (eventType) { case "Completed": ... case "SendFailed": ... }
    return Ok();
}
```

### Node.js (Express)

```ts
import express from 'express';
import crypto from 'crypto';

const app = express();

app.post('/webhooks/boldsign', express.raw({ type: 'application/json' }), (req, res) => {
  const body = req.body.toString('utf8');
  const header = req.get('X-BoldSign-Signature') ?? '';
  const parts: Record<string, string[]> = {};
  for (const p of header.split(',')) {
    const [k, v] = p.trim().split('=', 2);
    if (k && v) (parts[k] ??= []).push(v);
  }
  const t = parts.t?.[0];
  if (!t) return res.sendStatus(401);
  const expected = crypto.createHmac('sha256', process.env.BOLDSIGN_WEBHOOK_SECRET!)
    .update(`${t}.${body}`).digest('hex');
  const ok = [...(parts.s0 ?? []), ...(parts.s1 ?? [])].some(sig =>
    sig.length === expected.length && crypto.timingSafeEqual(Buffer.from(sig.toLowerCase()), Buffer.from(expected)));
  if (!ok || Math.abs(Date.now() / 1000 - Number(t)) > 300) return res.sendStatus(401);

  const payload = JSON.parse(body);
  const eventType = payload.event?.eventType;
  const documentId = payload.data?.documentId;
  // switch (eventType) { case 'Completed': ... case 'SendFailed': ... }
  res.sendStatus(200);
});
```

### Python (Flask)

```python
from flask import request, abort
from boldsign.webhook_utility import WebhookUtility

@app.post("/webhooks/boldsign")
def boldsign_webhook():
    body = request.get_data(as_text=True)
    try:
        WebhookUtility.validate_signature(body, request.headers.get("X-BoldSign-Signature", ""),
                                          os.environ["BOLDSIGN_WEBHOOK_SECRET"])
    except Exception:
        abort(401)
    event = WebhookUtility.parse_event(body)
    event_type = event.event.event_type
    # if event_type == "Completed": ... elif event_type == "SendFailed": ...
    return "", 200
```

### Java (Spring)

```java
import com.boldsign.WebhookUtility;
import com.boldsign.model.WebhookEvent;

@PostMapping("/webhooks/boldsign")
public ResponseEntity<Void> boldSignWebhook(@RequestBody String body,
        @RequestHeader("X-BoldSign-Signature") String signature) {
    try {
        WebhookUtility.validateSignature(body, signature, System.getenv("BOLDSIGN_WEBHOOK_SECRET"));
        WebhookEvent event = WebhookUtility.parseEvent(body);
        String eventType = String.valueOf(event.getEvent().getEventType());
        // switch (eventType) { case "Completed": ... case "SendFailed": ... }
        return ResponseEntity.ok().build();
    } catch (Exception e) {
        return ResponseEntity.status(401).build();
    }
}
```

### PHP

```php
use BoldSign\WebhookUtility;

$body = file_get_contents('php://input');
$signature = $_SERVER['HTTP_X_BOLDSIGN_SIGNATURE'] ?? '';
try {
    WebhookUtility::validateSignature($body, $signature, getenv('BOLDSIGN_WEBHOOK_SECRET'));
} catch (Exception $e) {
    http_response_code(401);
    exit;
}
$event = WebhookUtility::parseEvent($body);
$eventType = $event->getEvent()->getEventType();
// switch ($eventType) { case 'Completed': ... case 'SendFailed': ... }
http_response_code(200);
```

## On Completed

Replace DocuSign `getDocument(..., 'combined')` and `getDocument(..., 'certificate')` with BoldSign `downloadDocument` and `downloadAuditLog` (see the language file, section 7).
