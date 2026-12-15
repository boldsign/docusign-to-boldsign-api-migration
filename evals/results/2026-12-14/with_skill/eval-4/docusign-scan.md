# DocuSign usage scan

Root: `<repo>/evals/fixtures`  
Files scanned: 10. Files with DocuSign usage: 6. Findings: 116.

## Summary

| Effort | Count |
| --- | --- |
| direct | 60 |
| change | 51 |
| manual | 5 |

| Category | Count |
| --- | --- |
| Setup | 39 |
| Send | 24 |
| Embedded | 18 |
| Recipients | 12 |
| Tabs | 11 |
| Templates | 7 |
| Lifecycle | 3 |
| Webhooks | 2 |

## Languages

| Language | Files | Reference |
| --- | --- | --- |
| Node.js | 1 | `references/nodejs.md` |
| C# | 1 | `references/csharp.md` |
| Java | 1 | `references/java.md` |
| Python | 1 | `references/python.md` |
| PHP | 1 | `references/php.md` |

## Packages to replace

| File | Line | Language | Replace with |
| --- | --- | --- | --- |
| `node/package.json` | 1 | Node.js | boldsign (npm) |
| `csharp/App.csproj` | 1 | C# | BoldSign.Api (NuGet) |
| `java/pom.xml` | 1 | Java | com.boldsign:boldsign-java (Maven) |
| `python/requirements.txt` | 2 | Python | boldsign (PyPI) |
| `php/composer.json` | 1 | PHP | boldsign/boldsign-php (Composer) |

## Needs a decision (no direct equivalent)

- `node/send.js:15` `docusign.Witness.constructFromObject`: No equivalent recipient type; redesign the flow
- `python/sign.py:1` `CompositeTemplate`: Send using multiple templates or template mergeAndSend
- `python/sign.py:7` `formula_tabs`: FormField fieldType Formula; rewrite the expression
- `python/sign.py:9` `composite_templates`: Send using multiple templates or template mergeAndSend
- `php/send.php:8` `'approve_tabs'`: No equivalent; handle in app logic

## Findings by file

### `.env.example` (Config)

| Line | DocuSign | BoldSign | Effort | See |
| --- | --- | --- | --- | --- |
| 1 | `DOCUSIGN_ACCOUNT_ID` | BOLDSIGN_API_KEY, BOLDSIGN_WEBHOOK_SECRET, BOLDSIGN_BASE_URL | direct | references/rest-and-status.md, 10. Configuration |
| 2 | `demo.docusign.net` | https://api.boldsign.com (US) or https://eu-api.boldsign.com (EU) | direct | references/rest-and-status.md, 1. Client setup |
| 2 | `DOCUSIGN_BASE_PATH` | BOLDSIGN_API_KEY, BOLDSIGN_WEBHOOK_SECRET, BOLDSIGN_BASE_URL | direct | references/rest-and-status.md, 10. Configuration |

### `node/send.js` (Node.js)

| Line | DocuSign | BoldSign | Effort | See |
| --- | --- | --- | --- | --- |
| 1 | `docusign-esign` | Import the BoldSign SDK | direct | references/nodejs.md, 1. Client setup |
| 2 | `accountId` | Remove: BoldSign takes the account from the API key | direct | references/nodejs.md, 1. Client setup |
| 4 | `demo.docusign.net` | https://api.boldsign.com (US) or https://eu-api.boldsign.com (EU) | direct | references/nodejs.md, 1. Client setup |
| 5 | `requestJWTUserToken` | API key (server-to-server) or BoldSign OAuth; delete token code | change | references/nodejs.md, 1. Client setup |
| 5 | `DOCUSIGN_INTEGRATION_KEY` | BOLDSIGN_API_KEY, BOLDSIGN_WEBHOOK_SECRET, BOLDSIGN_BASE_URL | direct | references/nodejs.md, 10. Configuration |
| 6 | `EnvelopesApi` | DocumentApi (C#: DocumentClient) | direct | references/nodejs.md, 2. Send an envelope |
| 7 | `clientUserId` | Remove; call getEmbeddedSignLink after send; set disableEmails if signers must not get email | change | references/nodejs.md, 5. Embedded signing |
| 7 | `TemplateRole` | Role with roleIndex (look up the index from template properties) | change | references/nodejs.md, 4. Templates |
| 7 | `roleName` | roleIndex (1 to 50) | change | references/nodejs.md, 4. Templates |
| 8 | `EnvelopeDefinition` | SendForSign (or SendForSignFromTemplateForm) | change | references/nodejs.md, 2. Send an envelope |
| 10 | `templateRoles` | roles on SendForSignFromTemplateForm | change | references/nodejs.md, 4. Templates |
| 11 | `status = 'created'` | createEmbeddedRequestUrlDocument (save draft) then draftSend | change | references/nodejs.md, 6. Embedded sending and drafts |
| 12 | `eventNotification` | Account-level BoldSign webhook; remove from each send | change | webhooks.md |
| 13 | `accountId` | Remove: BoldSign takes the account from the API key | direct | references/nodejs.md, 1. Client setup |
| 13 | `createEnvelope` | sendDocument, or sendUsingTemplate when templateId is set; async: handle SendFailed | change | references/nodejs.md, 2. Send an envelope |
| 14 | `accountId` | Remove: BoldSign takes the account from the API key | direct | references/nodejs.md, 1. Client setup |
| 14 | `returnUrl` | redirectUrl | direct | references/nodejs.md, 5. Embedded signing |
| 14 | `createSenderView` | createEmbeddedRequestUrlDocument; returns sendUrl | change | references/nodejs.md, 6. Embedded sending and drafts |
| 15 | `docusign.Witness.constructFromObject` | No equivalent recipient type; redesign the flow | manual | references/nodejs.md, 3. Recipients |
| 16 | `accountId` | Remove: BoldSign takes the account from the API key | direct | references/nodejs.md, 1. Client setup |
| 16 | `'voided'` | revokeDocument with a message | change | references/nodejs.md, 8. Remind, void, delete |

### `csharp/EnvelopeService.cs` (C#)

| Line | DocuSign | BoldSign | Effort | See |
| --- | --- | --- | --- | --- |
| 1 | `using DocuSign.eSign` | Import the BoldSign SDK | direct | references/csharp.md, 1. Client setup |
| 2 | `using DocuSign.eSign` | Import the BoldSign SDK | direct | references/csharp.md, 1. Client setup |
| 3 | `using DocuSign.eSign` | Import the BoldSign SDK | direct | references/csharp.md, 1. Client setup |
| 6 | `accountId` | Remove: BoldSign takes the account from the API key | direct | references/csharp.md, 1. Client setup |
| 7 | `demo.docusign.net` | https://api.boldsign.com (US) or https://eu-api.boldsign.com (EU) | direct | references/csharp.md, 1. Client setup |
| 8 | `EnvelopesApi` | DocumentApi (C#: DocumentClient) | direct | references/csharp.md, 2. Send an envelope |
| 9 | `new Signer` | DocumentSigner with signerType Signer; tabs move to formFields | change | references/csharp.md, 2. Send an envelope |
| 9 | `RoutingOrder` | signerOrder + enableSigningOrder true on the send | change | references/csharp.md, 3. Recipients |
| 9 | `ClientUserId` | Remove; call getEmbeddedSignLink after send; set disableEmails if signers must not get email | change | references/csharp.md, 5. Embedded signing |
| 10 | `new Tabs` | formFields list on the signer | change | references/csharp.md, 2. Send an envelope |
| 10 | `XPosition` | bounds Rectangle(x, y, width, height) as numbers | change | references/csharp.md, 2. Send an envelope |
| 10 | `AnchorString` | Text tags in the file with useTextTags true, or fixed coordinates | change | references/csharp.md, 2. Send an envelope |
| 10 | `SignHereTabs` | FormField fieldType Signature | direct | Tabs to form fields (SKILL.md) |
| 11 | `InPersonSigner` | DocumentSigner signerType InPersonSigner + hostEmail (host must be in your BoldSign org) | change | references/csharp.md, 3. Recipients |
| 12 | `EnvelopeDefinition` | SendForSign (or SendForSignFromTemplateForm) | change | references/csharp.md, 2. Send an envelope |
| 12 | `EmailSubject` | title | direct | references/csharp.md, 2. Send an envelope |
| 13 | `accountId` | Remove: BoldSign takes the account from the API key | direct | references/csharp.md, 1. Client setup |
| 13 | `CreateEnvelope` | sendDocument, or sendUsingTemplate when templateId is set; async: handle SendFailed | change | references/csharp.md, 2. Send an envelope |
| 14 | `accountId` | Remove: BoldSign takes the account from the API key | direct | references/csharp.md, 1. Client setup |
| 14 | `RecipientViewRequest` | getEmbeddedSignLink(documentId, signerEmail, countryCode, phoneNumber, signLinkValidTill, redirectUrl) | change | references/csharp.md, 5. Embedded signing |
| 14 | `CreateRecipientView` | getEmbeddedSignLink; returns signLink | change | references/csharp.md, 5. Embedded signing |
| 14 | `ReturnUrl` | redirectUrl | direct | references/csharp.md, 5. Embedded signing |
| 14 | `FrameAncestors` | Remove: no equivalent setting | direct | references/csharp.md, 5. Embedded signing |

### `java/Sender.java` (Java)

| Line | DocuSign | BoldSign | Effort | See |
| --- | --- | --- | --- | --- |
| 1 | `com.docusign.esign` | Import the BoldSign SDK | direct | references/java.md, 1. Client setup |
| 1 | `EnvelopesApi` | DocumentApi (C#: DocumentClient) | direct | references/java.md, 2. Send an envelope |
| 2 | `com.docusign.esign` | Import the BoldSign SDK | direct | references/java.md, 1. Client setup |
| 3 | `com.docusign.esign` | Import the BoldSign SDK | direct | references/java.md, 1. Client setup |
| 6 | `accountId` | Remove: BoldSign takes the account from the API key | direct | references/java.md, 1. Client setup |
| 7 | `demo.docusign.net` | https://api.boldsign.com (US) or https://eu-api.boldsign.com (EU) | direct | references/java.md, 1. Client setup |
| 8 | `EnvelopesApi` | DocumentApi (C#: DocumentClient) | direct | references/java.md, 2. Send an envelope |
| 9 | `InPersonSigner` | DocumentSigner signerType InPersonSigner + hostEmail (host must be in your BoldSign org) | change | references/java.md, 3. Recipients |
| 11 | `RoutingOrder` | signerOrder + enableSigningOrder true on the send | change | references/java.md, 3. Recipients |
| 12 | `TemplateRole` | Role with roleIndex (look up the index from template properties) | change | references/java.md, 4. Templates |
| 13 | `RoleName` | roleIndex (1 to 50) | change | references/java.md, 4. Templates |
| 14 | `EnvelopeDefinition` | SendForSign (or SendForSignFromTemplateForm) | change | references/java.md, 2. Send an envelope |
| 15 | `setStatus("created")` | createEmbeddedRequestUrlDocument (save draft) then draftSend | change | references/java.md, 6. Embedded sending and drafts |
| 16 | `accountId` | Remove: BoldSign takes the account from the API key | direct | references/java.md, 1. Client setup |
| 16 | `createEnvelope` | sendDocument, or sendUsingTemplate when templateId is set; async: handle SendFailed | change | references/java.md, 2. Send an envelope |
| 17 | `accountId` | Remove: BoldSign takes the account from the API key | direct | references/java.md, 1. Client setup |
| 17 | `getEnvelope` | getProperties | direct | references/java.md, 7. Status, download, list |

### `python/sign.py` (Python)

| Line | DocuSign | BoldSign | Effort | See |
| --- | --- | --- | --- | --- |
| 1 | `docusign_esign` | Import the BoldSign SDK | direct | references/python.md, 1. Client setup |
| 1 | `EnvelopesApi` | DocumentApi (C#: DocumentClient) | direct | references/python.md, 2. Send an envelope |
| 1 | `EnvelopeDefinition` | SendForSign (or SendForSignFromTemplateForm) | change | references/python.md, 2. Send an envelope |
| 1 | `CarbonCopy` | cc list of DocumentCC (email only) | direct | references/python.md, 2. Send an envelope |
| 1 | `CompositeTemplate` | Send using multiple templates or template mergeAndSend | manual | references/python.md, 4. Templates |
| 1 | `RecipientViewRequest` | getEmbeddedSignLink(documentId, signerEmail, countryCode, phoneNumber, signLinkValidTill, redirectUrl) | change | references/python.md, 5. Embedded signing |
| 3 | `account_id` | Remove: BoldSign takes the account from the API key | direct | references/python.md, 1. Client setup |
| 5 | `demo.docusign.net` | https://api.boldsign.com (US) or https://eu-api.boldsign.com (EU) | direct | references/python.md, 1. Client setup |
| 6 | `Signer(` | DocumentSigner with signerType Signer; tabs move to formFields | change | references/python.md, 2. Send an envelope |
| 6 | `routing_order` | signerOrder + enableSigningOrder true on the send | change | references/python.md, 3. Recipients |
| 6 | `client_user_id` | Remove; call getEmbeddedSignLink after send; set disableEmails if signers must not get email | change | references/python.md, 5. Embedded signing |
| 7 | `Tabs(` | formFields list on the signer | change | references/python.md, 2. Send an envelope |
| 7 | `anchor_string` | Text tags in the file with useTextTags true, or fixed coordinates | change | references/python.md, 2. Send an envelope |
| 7 | `sign_here_tabs` | FormField fieldType Signature | direct | Tabs to form fields (SKILL.md) |
| 7 | `formula_tabs` | FormField fieldType Formula; rewrite the expression | manual | Tabs to form fields (SKILL.md) |
| 8 | `CarbonCopy` | cc list of DocumentCC (email only) | direct | references/python.md, 2. Send an envelope |
| 9 | `EnvelopeDefinition` | SendForSign (or SendForSignFromTemplateForm) | change | references/python.md, 2. Send an envelope |
| 9 | `email_subject` | title | direct | references/python.md, 2. Send an envelope |
| 9 | `composite_templates` | Send using multiple templates or template mergeAndSend | manual | references/python.md, 4. Templates |
| 10 | `EnvelopesApi` | DocumentApi (C#: DocumentClient) | direct | references/python.md, 2. Send an envelope |
| 11 | `account_id` | Remove: BoldSign takes the account from the API key | direct | references/python.md, 1. Client setup |
| 11 | `create_envelope` | sendDocument, or sendUsingTemplate when templateId is set; async: handle SendFailed | change | references/python.md, 2. Send an envelope |
| 12 | `account_id` | Remove: BoldSign takes the account from the API key | direct | references/python.md, 1. Client setup |
| 12 | `RecipientViewRequest` | getEmbeddedSignLink(documentId, signerEmail, countryCode, phoneNumber, signLinkValidTill, redirectUrl) | change | references/python.md, 5. Embedded signing |
| 12 | `create_recipient_view` | getEmbeddedSignLink; returns signLink | change | references/python.md, 5. Embedded signing |
| 12 | `return_url` | redirectUrl | direct | references/python.md, 5. Embedded signing |
| 13 | `account_id` | Remove: BoldSign takes the account from the API key | direct | references/python.md, 1. Client setup |
| 13 | `get_document` | downloadDocument ('combined') or downloadAuditLog ('certificate') | direct | references/python.md, 7. Status, download, list |

### `php/send.php` (PHP)

| Line | DocuSign | BoldSign | Effort | See |
| --- | --- | --- | --- | --- |
| 2 | `DocuSign\eSign` | Import the BoldSign SDK | direct | references/php.md, 1. Client setup |
| 2 | `EnvelopesApi` | DocumentApi (C#: DocumentClient) | direct | references/php.md, 2. Send an envelope |
| 3 | `DocuSign\eSign` | Import the BoldSign SDK | direct | references/php.md, 1. Client setup |
| 4 | `DocuSign\eSign` | Import the BoldSign SDK | direct | references/php.md, 1. Client setup |
| 4 | `RecipientViewRequest` | getEmbeddedSignLink(documentId, signerEmail, countryCode, phoneNumber, signLinkValidTill, redirectUrl) | change | references/php.md, 5. Embedded signing |
| 6 | `$accountId` | Remove: BoldSign takes the account from the API key | direct | references/php.md, 1. Client setup |
| 7 | `new Signer` | DocumentSigner with signerType Signer; tabs move to formFields | change | references/php.md, 2. Send an envelope |
| 7 | `'routing_order'` | signerOrder + enableSigningOrder true on the send | change | references/php.md, 3. Recipients |
| 7 | `'client_user_id'` | Remove; call getEmbeddedSignLink after send; set disableEmails if signers must not get email | change | references/php.md, 5. Embedded signing |
| 8 | `DocuSign\eSign` | Import the BoldSign SDK | direct | references/php.md, 1. Client setup |
| 8 | `Tabs(` | formFields list on the signer | change | references/php.md, 2. Send an envelope |
| 8 | `'sign_here_tabs'` | FormField fieldType Signature | direct | Tabs to form fields (SKILL.md) |
| 8 | `'approve_tabs'` | No equivalent; handle in app logic | manual | Tabs to form fields (SKILL.md) |
| 9 | `DocuSign\eSign` | Import the BoldSign SDK | direct | references/php.md, 1. Client setup |
| 9 | `EnvelopeDefinition` | SendForSign (or SendForSignFromTemplateForm) | change | references/php.md, 2. Send an envelope |
| 9 | `status' => 'created'` | createEmbeddedRequestUrlDocument (save draft) then draftSend | change | references/php.md, 6. Embedded sending and drafts |
| 9 | `email_subject` | title | direct | references/php.md, 2. Send an envelope |
| 10 | `$accountId` | Remove: BoldSign takes the account from the API key | direct | references/php.md, 1. Client setup |
| 10 | `createEnvelope` | sendDocument, or sendUsingTemplate when templateId is set; async: handle SendFailed | change | references/php.md, 2. Send an envelope |
| 11 | `$accountId` | Remove: BoldSign takes the account from the API key | direct | references/php.md, 1. Client setup |
| 11 | `RecipientViewRequest` | getEmbeddedSignLink(documentId, signerEmail, countryCode, phoneNumber, signLinkValidTill, redirectUrl) | change | references/php.md, 5. Embedded signing |
| 11 | `createRecipientView` | getEmbeddedSignLink; returns signLink | change | references/php.md, 5. Embedded signing |
| 11 | `'return_url'` | redirectUrl | direct | references/php.md, 5. Embedded signing |
| 12 | `X_DOCUSIGN_SIGNATURE` | X-BoldSign-Signature: HMAC-SHA256 of 't.body', see webhooks.md | change | webhooks.md |
