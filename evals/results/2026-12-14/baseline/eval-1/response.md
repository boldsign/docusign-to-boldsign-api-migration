I migrated `evals/fixtures/node/send.js` from `docusign-esign` to the `boldsign` Node SDK, and updated `package.json` to swap the dependency. I checked the file with `node --check` only. I haven't run it against the BoldSign API, and I wrote the SDK class and method names from memory. Check them against the `boldsign` package version you install before you rely on this.

## What changed

| DocuSign | BoldSign |
|---|---|
| `ApiClient` + `requestJWTUserToken(...)` (JWT grant) | API key: `templateApi.setApiKey(process.env.BOLDSIGN_API_KEY)`. The key replaces the JWT grant, `userId`, private key and `accountId`. |
| `setBasePath('https://demo.docusign.net/restapi')` | `https://api.boldsign.com` (US) or `https://api-eu.boldsign.com` (EU). You can override it with `BOLDSIGN_BASE_PATH`. |
| `TemplateRole` matched by `roleName: 'Employee'` | `Role` matched by `roleIndex` (the role's 1-based position in the template), plus `signerName` and `signerEmail`. |
| `createEnvelope` with `status: 'created'` + `createSenderView` | One call: `templateApi.createEmbeddedRequestUrl(templateId, ...)`. It returns `documentId` and `sendUrl`. |
| `returnUrl` | `redirectUrl` |
| `envelopesApi.update(... status: 'voided', voidedReason)` | `documentApi.revokeDocument(documentId, { message })` |

## Things you need to act on
1. **Recreate the template in BoldSign.** `T1` is a DocuSign template ID, so set it to the new BoldSign template ID. Also make sure the Employee role is role index 1 in that template.
2. **Webhooks:** BoldSign has no per-document webhook URL like DocuSign's `eventNotification`. Register `https://x/hook` once under Settings > Webhooks in BoldSign. The payloads and signature checks are different from DocuSign Connect, so the handler needs updating too.
3. **`clientUserId`** has no BoldSign equivalent. If you need embedded signing, get a signing URL from `documentApi.getEmbeddedSignLink(documentId, signerEmail, ...)` after the document has been sent.
4. **Witness:** BoldSign has no witness recipient type. The original created a `Witness` object but never used it. If you really need a witness, add them to the template as an extra signer role.
5. **Void vs. draft:** you can only revoke a document after it has been sent. Your flow revokes straight after creating the draft. If the sender hasn't completed the embedded send yet, delete the draft with `documentApi.deleteDocument(documentId)` instead.
6. **Credentials:** remove `DOCUSIGN_INTEGRATION_KEY` and the RSA key, and add `BOLDSIGN_API_KEY`. Keep the key in your secrets store, not in code.

## Bugs in the original
- `userId` and `key` were never defined.
- `view` was computed and then thrown away.

The migrated `send` now returns `{ documentId, view }`. I kept the `accountId` parameter so existing callers still work, but it isn't used.

Install with: `npm uninstall docusign-esign && npm install boldsign`
