I've migrated `evals/fixtures/node/send.js` to BoldSign. The new file is `send.js`, and `package.json` now depends on `boldsign` instead of `docusign-esign`. I checked that the file parses and that every BoldSign class and method it uses exists in `boldsign` v4.0.0. I made no API calls, so the flow hasn't been run against BoldSign yet.

## What changed

| Line | DocuSign | BoldSign |
| --- | --- | --- |
| 1 | `require('docusign-esign')` | `require('boldsign')`: `TemplateApi`, `DocumentApi`, `Role`, `EmbeddedSendTemplateFormRequest`, `RevokeDocument` |
| 2, 13, 14, 16 | `accountId` on the function and on every call | Removed. BoldSign gets the account from the API key, so `send()` takes no arguments now |
| 3–5 | `ApiClient`, `demo.docusign.net`, `requestJWTUserToken` | API key from `BOLDSIGN_API_KEY` and base URL from `BOLDSIGN_BASE_URL`. All JWT code is gone |
| 7 | `TemplateRole` with `roleName: 'Employee'` | `Role` with `roleIndex`, found once from `templateApi.getProperties()` and cached (`roleIndexFor`) |
| 7 | `clientUserId: '1001'` | Removed. For embedded signing later, call `documentApi.getEmbeddedSignLink(documentId, 'a@b.com', undefined, undefined, validTill, redirectUrl)` |
| 8–11, 13–14 | `EnvelopeDefinition` with `status: 'created'` + `createEnvelope` + `createSenderView` | A single call, `templateApi.createEmbeddedRequestUrlTemplate(templateId, req)`. It creates a **Draft** from the template and returns `{ documentId, sendUrl }` |
| 12 | `eventNotification: { url: 'https://x/hook' }` | Removed. BoldSign has no per-document webhooks (see below) |
| 14 | `returnUrl` | `redirectUrl` |
| 15 | `Witness` | No BoldSign equivalent. Left out and marked `TODO(boldsign-migration)` |
| 16 | `update(... status: 'voided', voidedReason)` | `documentApi.revokeDocument(documentId, { message })`. The status becomes `Revoked` |

I also fixed and changed a few things in the original:
- It referenced `userId` and `key`, which were never defined, so it couldn't run as written. Removing the JWT code removed both.
- I added `module.exports = { send }`.
- `view` now holds `{ url: sendUrl }`, the same shape as DocuSign's sender view.

## Decisions you need to make

1. **Template ID.** DocuSign template `T1` doesn't exist in BoldSign. Recreate it in BoldSign, give it a role named `Employee`, and set `BOLDSIGN_TEMPLATE_ID`. BoldSign creates templates asynchronously; it fires `TemplateCreated` when one is ready.
2. **Emails to the embedded signer.** DocuSign doesn't email a recipient that has a `clientUserId`. To keep that, I set `disableEmails = true`. That switches off email for **every** recipient on the document. If any recipient should still get email, delete that line.
3. **Void right after creating the draft.** The original voids the envelope as soon as it creates it. DocuSign normally rejects voiding a draft, so this probably never worked. I mapped it to `revokeDocument`. If the document is still a Draft at that point (the sender hasn't sent it from `sendUrl`), use `documentApi.deleteDocument(documentId)` instead. It's marked with a TODO.
4. **Witness.** BoldSign has no Witness recipient type. The original built one but never attached it to the envelope, so nothing is lost. If you do need a witness, add another signer role to the template.
5. **Webhook.** Register `https://x/hook` once as an account-level webhook in BoldSign (Settings > Webhooks), store its secret in `BOLDSIGN_WEBHOOK_SECRET`, and filter events by `data.documentId`. Always check the HMAC signature in `X-BoldSign-Signature` before trusting a payload:

```js
const crypto = require('crypto');
app.post('/hook', express.raw({ type: 'application/json' }), (req, res) => {
  const body = req.body.toString('utf8');
  const parts = {};
  for (const p of (req.get('X-BoldSign-Signature') || '').split(',')) {
    const [k, v] = p.trim().split('=', 2);
    if (k && v) (parts[k] = parts[k] || []).push(v);
  }
  const t = parts.t && parts.t[0];
  if (!t) return res.sendStatus(401);
  const expected = crypto.createHmac('sha256', process.env.BOLDSIGN_WEBHOOK_SECRET)
    .update(`${t}.${body}`).digest('hex');
  const ok = [...(parts.s0 || []), ...(parts.s1 || [])].some(sig =>
    sig.length === expected.length && crypto.timingSafeEqual(Buffer.from(sig.toLowerCase()), Buffer.from(expected)));
  if (!ok || Math.abs(Date.now() / 1000 - Number(t)) > 300) return res.sendStatus(401);
  const { event, data } = JSON.parse(body);
  // event.eventType: DraftCreated, Sent, SendFailed, Completed, Revoked, ...
  res.sendStatus(200);
});
```

## Other behaviour differences

- **Sending is asynchronous.** When the sender clicks Send in the embedded page, BoldSign finishes processing in the background. Watch for the `Sent` or `SendFailed` webhook.
- **Link lifetime.** A BoldSign sending or signing link stays valid until its expiry (`sendLinkValidTill` / `signLinkValidTill`). DocuSign's lasts about 5 minutes and works once. Still create links when you need them.
- **Rate limits.** Use webhooks rather than polling for status.

## Configuration

```bash
# Remove
DOCUSIGN_INTEGRATION_KEY=  DOCUSIGN_USER_ID=  DOCUSIGN_ACCOUNT_ID=  DOCUSIGN_PRIVATE_KEY=
# Add
BOLDSIGN_API_KEY=
BOLDSIGN_WEBHOOK_SECRET=
BOLDSIGN_BASE_URL=https://api.boldsign.com   # https://eu-api.boldsign.com for EU accounts
BOLDSIGN_TEMPLATE_ID=
```

Then run `npm uninstall docusign-esign && npm install boldsign`.

## Test checklist (BoldSign sandbox: https://account.boldsign.com/signup?planId=1076)

- [ ] Recreate the template with an `Employee` role, and confirm `roleIndexFor` finds its index
- [ ] `send()` returns a `documentId` and a working `sendUrl`, and the document shows as `Draft`
- [ ] The embedded sending page opens, and after sending you land on `https://x`
- [ ] No emails go out while `disableEmails` is true (or they do, if you removed it)
- [ ] The webhook endpoint accepts correctly signed events and rejects a bad signature or an old timestamp
- [ ] Revoking a sent document gives status `Revoked`, and deleting an unsent draft works
- [ ] An embedded signing link from `getEmbeddedSignLink` works for `a@b.com` (if you use embedded signing)

Run every flow in the sandbox before you go live. API reference: https://developers.boldsign.com
