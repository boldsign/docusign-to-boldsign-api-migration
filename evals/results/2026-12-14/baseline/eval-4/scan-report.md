# DocuSign usage scan: `evals/fixtures`

Date: 2026-12-14. Method: I listed all 13 files and read each one, then ran a case-insensitive grep for DocuSign identifiers. This is a static read only. No APIs were called.

## 1. Summary

| Area | Files | DocuSign? |
|---|---|---|
| csharp | `App.csproj`, `EnvelopeService.cs` | Yes. `DocuSign.eSign` 6.8.0 |
| java | `pom.xml`, `Sender.java` | Yes. `docusign-esign-java` 6.0.0 |
| node | `package.json`, `send.js` | Yes. `docusign-esign` ^8.0.0 |
| php | `composer.json`, `send.php` | Yes. `docusign/esign-client` ^7.0 |
| python | `requirements.txt`, `sign.py` | Yes. `docusign-esign` 3.25.0 |
| config | `.env.example` | Yes. 2 env vars |
| clean | `boldsign_send.ts`, `other.py` | No. False positives only |

That makes 5 languages, 5 dependency manifests, 5 source files and 1 config file to migrate. Altogether there are about 60 lines of DocuSign code.

## 2. Findings by file

### csharp/App.csproj
- L1: `PackageReference DocuSign.eSign 6.8.0`. Remove it and add the replacement SDK.

### csharp/EnvelopeService.cs
- L1-3: `using DocuSign.eSign.{Api,Client,Model}`
- L7: `ApiClient("https://demo.docusign.net/restapi")`. The demo base URL is hardcoded.
- L8: `EnvelopesApi`
- L9: `Signer` with `RoutingOrder` and `ClientUserId`. `ClientUserId` means embedded signing.
- L10: `Tabs` / `SignHere` with `AnchorString` and `XPosition`. These are anchor-based field placement.
- L11: `InPersonSigner` (`HostEmail`, `SignerName`). This is in-person (hosted) signing.
- L12: `EnvelopeDefinition`, `Status="sent"`
- L13: `CreateEnvelope`
- L14: `CreateRecipientView` with `RecipientViewRequest` (`ReturnUrl`, `FrameAncestors`). This is the embedded signing URL, including iframe ancestors.

### java/pom.xml
- L1: `com.docusign:docusign-esign-java:6.0.0`

### java/Sender.java
- L1-3: imports `com.docusign.esign.*`
- L7: `ApiClient` with the hardcoded demo URL
- L9-11: `InPersonSigner`, `setHostEmail`, `setRoutingOrder`
- L12-13: `TemplateRole` / `setRoleName("Employee")`. This is template role mapping, but no `templateId` is set. It looks incomplete or buggy in the source.
- L14-15: `EnvelopeDefinition`, `status="created"`, so the envelope is created as a draft.
- L16: `createEnvelope`
- L17-18: `getEnvelope` and `getStatus`. This is a status poll.

### node/package.json
- L1: `docusign-esign ^8.0.0`

### node/send.js
- L1: `require('docusign-esign')`
- L4: `setBasePath` with the demo URL
- L5: `requestJWTUserToken(DOCUSIGN_INTEGRATION_KEY, userId, ['signature'], key, 3600)`. This is JWT Grant auth. Note that `userId` and `key` are undefined in the fixture.
- L7: `TemplateRole` with `clientUserId`, so a template is sent with an embedded recipient.
- L9-11: `templateId='T1'`, `templateRoles`, `status='created'` (draft)
- L12: `eventNotification` with a URL. This is a per-envelope webhook (Connect).
- L13: `createEnvelope`
- L14: `createSenderView`. This is the embedded sending/prepare UI.
- L15: `Witness` recipient
- L16: `update` with `status:'voided'` and `voidedReason`. This voids the envelope.

### php/composer.json
- L1: `docusign/esign-client ^7.0`

### php/send.php
- L2-4: `use DocuSign\eSign\...`
- L7: `Signer` with `routing_order` and `client_user_id`
- L8: `Tabs` with `sign_here_tabs` and `approve_tabs`
- L9: `EnvelopeDefinition`, `status='created'`
- L10: `createEnvelope`
- L11: `createRecipientView` (embedded signing)
- L12: `$_SERVER['HTTP_X_DOCUSIGN_SIGNATURE_1']`. This is Connect HMAC webhook verification. It reads the signature header, but nothing in the fixture verifies it.

### python/requirements.txt
- L2: `docusign-esign==3.25.0`

### python/sign.py
- L1: imports `ApiClient, EnvelopesApi, EnvelopeDefinition, Signer, CarbonCopy, SignHere, Tabs, Recipients, RecipientViewRequest, CompositeTemplate`
- L5: `api_client.host` set to the demo URL
- L6-7: `Signer` with `routing_order`, `client_user_id`, `SignHere(anchor_string)` and `formula_tabs`
- L8: `CarbonCopy` recipient
- L9: `EnvelopeDefinition` with `composite_templates`, `status="sent"`
- L11: `create_envelope`
- L12: `create_recipient_view` (embedded signing)
- L13: `get_document(..., "combined", ...)`. This downloads the combined PDF.

### .env.example
- L1: `DOCUSIGN_ACCOUNT_ID`
- L2: `DOCUSIGN_BASE_PATH=https://demo.docusign.net/restapi`
- `node/send.js` also reads `DOCUSIGN_INTEGRATION_KEY`, but that variable is not in `.env.example`.

### False positives (no action)
- `clean/boldsign_send.ts`: this file already uses the `boldsign` SDK. The only "docusign" match is the string literal `'not docusign'`. `Signer`, `signerOrder` and `accountId` are generic names.
- `clean/other.py`: `Signer`, `account_id` and `get_document` are generic names with no DocuSign import.

## 3. Feature inventory (how often each appears)

| DocuSign feature | Where | Count |
|---|---|---|
| Create/send envelope (`createEnvelope`) | cs, java, node, php, py | 5 |
| Hardcoded demo base URL | cs, java, node, py, .env | 5 |
| Routing order | cs, java, php, py | 4 |
| Embedded signer (`clientUserId`) | cs, node, php, py | 4 |
| Draft status `created` | java, node, php | 3 |
| Embedded signing view (`createRecipientView`) | cs, php, py | 3 |
| Sign-here tabs / anchor strings | cs, php, py | 3 (anchors in 2) |
| In-person signer | cs, java | 2 |
| Template roles / templateId | java, node | 2 |
| Embedded sender view (`createSenderView`) | node | 1 |
| Void envelope | node | 1 |
| Get envelope status | java | 1 |
| Download combined document | py | 1 |
| CC recipient | py | 1 |
| Witness recipient | node | 1 |
| Composite templates | py | 1 |
| Formula tabs | py | 1 |
| Approve tabs | php | 1 |
| `frameAncestors` (iframe allow-list) | cs | 1 |
| JWT Grant auth | node | 1 |
| Per-envelope webhook (`eventNotification`) | node | 1 |
| Connect HMAC header verification | php | 1 |

## 4. Effort and risk per file

| File | Effort | Why |
|---|---|---|
| node/send.js | **High** | It has the most features: JWT auth, template send, draft, sender view, witness, webhook config and void. |
| python/sign.py | **Medium-High** | Composite templates and formula tabs have no simple 1:1 mapping. It also has a CC recipient and a combined download. |
| csharp/EnvelopeService.cs | **Medium** | In-person signer, anchor tabs, embedded signing and `FrameAncestors`. |
| php/send.php | **Medium** | Approve tabs, embedded signing and webhook signature verification. That last one is a security-sensitive rewrite. |
| java/Sender.java | **Low-Medium** | It is a small file, but the template role has no templateId, so you need to confirm what was intended. |
| Manifests (x5) and .env.example | **Low** | Swap the dependency and rename the env vars. |

**Overall: medium.** The code footprint is small (about 60 lines). The effort comes from spanning 5 language stacks and from a long tail of DocuSign-specific features. Rough estimate: 3-5 developer-days to rewrite and unit-test the fixtures, plus time to verify the unclear mappings against the target platform's docs and sandbox.

## 5. Items needing a decision or verification on the target platform

1. **Composite templates** (py): no direct equivalent is likely. You may need to split them into one template send per template, or merge templates.
2. **Formula tabs** (py) and **approve tabs** (php): check that the target supports these field types. Otherwise drop them or redesign.
3. **Witness recipient** (node): check support.
4. **Draft envelopes** (`status: created`): check how drafts are created on the target, and whether the sender view replaces them.
5. **Embedded sender view** (node) and **`frameAncestors`** (cs): check the target's embedded-request and iframe-domain configuration.
6. **Auth**: JWT Grant has to be replaced with the target's API key or OAuth flow. This involves secrets management and env var changes.
7. **Webhooks**: both `eventNotification` (node) and the `X-DocuSign-Signature-1` HMAC check (php) need rewriting. They move to the target's webhook registration model and signature header, and the event payload schema is different.
8. **IDs and status values**: envelope IDs, the `sent`/`created`/`voided` statuses and the `"combined"` document ID map to different concepts. Any stored IDs or status checks downstream need a translation layer.
9. **Java template bug**: there is a `TemplateRole` without a `templateId`. Clarify the intent before porting.
