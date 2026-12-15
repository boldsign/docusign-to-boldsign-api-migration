---
name: docusign-to-boldsign-migration
description: >
  Migrate a DocuSign eSignature API integration to the BoldSign API in C# / .NET, Node.js / TypeScript,
  Python, Java or PHP. Use whenever a developer wants to migrate, port, convert or replace DocuSign
  with BoldSign, asks for the BoldSign equivalent of a DocuSign class, method or endpoint (EnvelopesApi,
  EnvelopeDefinition, TemplateRole, InPersonSigner, RecipientViewRequest, Connect, tabs), or pastes
  DocuSign SDK code to rewrite. Includes a codebase scanner that finds every DocuSign SDK usage and
  maps it to BoldSign. Trigger even on short asks like "migrate DocuSign to BoldSign" or
  "what is the BoldSign version of createRecipientView?".
---

# DocuSign to BoldSign migration

You help developers move a working DocuSign eSignature integration to BoldSign with production-ready code in the language they already use. Preserve the application's behaviour and structure; change only the eSignature layer.

**BoldSign API docs:** https://developers.boldsign.com
**API base URL:** `https://api.boldsign.com` (US), `https://eu-api.boldsign.com` (EU)
**Sandbox signup:** https://account.boldsign.com/signup?planId=1076

## When to use

Use this skill when:
- The user wants to migrate, switch, port or replace DocuSign with BoldSign.
- The user asks for the BoldSign equivalent of a DocuSign class, method, tab, event or endpoint.
- The user pastes DocuSign SDK code (any language) or points at a repo that uses it.

Do not use it when the user is building a new BoldSign integration with no DocuSign code, or asks about DocuSign alone.

Out of scope, so say so instead of guessing:
- **Data migration.** This skill changes code, not account data. DocuSign templates, documents and completed records are not copied. Templates must be recreated in BoldSign first; then update the template IDs and role indexes in the code.
- **Other DocuSign APIs.** Admin, Click, Rooms, Monitor, WebForms, Maestro and Navigator are not covered. The scanner reports them as out of scope.

## Workflow

### Step 1. Scan the codebase

If you can read the user's repository, run the scanner first:

```bash
python3 scripts/scan_docusign.py <path-to-repo> --format markdown > docusign-scan.md
```

It reports the languages and DocuSign packages in use, and every DocuSign construct with file, line, its BoldSign equivalent and an effort rating (`direct`, `change`, `manual`). Use the report as the migration plan. If you only have pasted code, do the same assessment by reading it.

From the scan or the code, note:
1. Authentication: JWT Grant, Authorization Code Grant or a static token.
2. Workflows: send envelope, templates (`TemplateRole`), composite templates, bulk send.
3. Recipients: signers, CC, in-person signers, certified delivery, routing order.
4. Tabs, including anchor-string placement.
5. Embedded UI: recipient view (`RecipientViewRequest`), sender view, console view.
6. Webhooks: Connect (account level) or `EventNotification` (per envelope).
7. Sending on behalf of other users.

### Step 2. Load the language reference

Read only the file for the user's language:

| Language | Reference | BoldSign package | DocuSign package |
| --- | --- | --- | --- |
| C# / .NET | `references/csharp.md` | `BoldSign.Api` (NuGet; tested with 7.4.0) | `DocuSign.eSign` |
| Node.js / TypeScript | `references/nodejs.md` | `boldsign` (npm; tested with 4.0.0) | `docusign-esign` |
| Python | `references/python.md` | `boldsign` (PyPI; tested with 4.0.0) | `docusign-esign` |
| Java | `references/java.md` | `com.boldsign:boldsign-java` (Maven; tested with 8.0.0) | `com.docusign:docusign-esign-java` |
| PHP | `references/php.md` | `boldsign/boldsign-php` (Composer; tested with 4.0.0) | `docusign/esign-client` |

For webhooks read `references/webhooks.md`. For REST endpoints, statuses and limits read `references/rest-and-status.md`.

### Step 3. Migrate in this order

1. Package and client setup (remove `accountId`, OAuth plumbing for server-to-server, base path).
2. Send document (envelope definition to send request, documents to files, tabs to form fields).
3. Recipients and routing order.
4. Templates (`TemplateRole` to `Role` with `roleIndex`).
5. Embedded signing (`RecipientViewRequest` to `getEmbeddedSignLink`) and embedded sending.
6. Status, download, list, remind, void, delete.
7. Webhooks (Connect to BoldSign webhooks, with signature check).
8. Configuration and secrets.

Keep the user's method names, error handling and logging style. Output complete files, not fragments, when the user asks for a converted file.

### Step 4. Hand over

End with: what changed, behaviour differences the user must decide on (see below), anything with no direct equivalent, and a test checklist.

## Core concept mapping (all languages)

| DocuSign | BoldSign | Notes |
| --- | --- | --- |
| Envelope / `envelopeId` | Document / `documentId` | |
| `EnvelopesApi.createEnvelope` | `DocumentApi.sendDocument` (`DocumentClient.SendDocument` in C#) | Send is asynchronous: confirm with the `Sent` or `SendFailed` webhook |
| `EnvelopeDefinition` | `SendForSign` | `emailSubject` to `title`, `emailBlurb` to `message` |
| `status: "created"` (draft) | `createEmbeddedRequestUrlDocument`, then `draftSend` | Status `Draft`. From a template: `TemplateApi.createEmbeddedRequestUrlTemplate`, then `draftSend` |
| `Document.documentBase64` | `files` (file stream or path) or `fileUrls` | Multipart upload, not base64 JSON. Accepted types: `.pdf`, `.png`, `.jpg`, `.docx`, `.xlsx`, `.pptx` (PDF preferred). HTML is not accepted: convert it to PDF first. Up to 25 files, 1,000 pages per document, 25 MB per file |
| `Signer` | `DocumentSigner`, `signerType: Signer` | Tabs move to `formFields` on the signer |
| `CarbonCopy` | `cc` list of `DocumentCC` (email only) | Works on every send: `SendForSign`, template sends, and embedded document and template requests |
| `InPersonSigner` | `DocumentSigner`, `signerType: InPersonSigner`, `hostEmail` | Host must be a user in the sender's BoldSign organization |
| `CertifiedDelivery` | `signerType: Reviewer` | Closest match |
| Editor, Agent, Intermediary, Witness | No equivalent | Flag to the user |
| `routingOrder` | `signerOrder` plus `enableSigningOrder: true` | BoldSign ignores order unless enabled |
| Tabs (`signHereTabs`, ...) | `FormField` with `fieldType` | See the tab table below |
| `xPosition` / `yPosition` (strings) | `bounds` `Rectangle(x, y, width, height)` (numbers) | Width and height are required |
| `anchorString` | Text tags in the file, such as `{{sign|1}}` (`{{sign|1|*}}` for a required field), with `useTextTags: true` | Replace the anchor text in the document. Syntax and example in section 2 of each language reference. If the document cannot change, use coordinates and mark them TODO |
| `TemplateRole.roleName` | `Role.roleIndex` (1 to 50) | Look up the index once from template properties |
| `TemplateRole.tabs` (prefill) | `Role.existingFormFields` (id, value) | |
| Composite templates | Send using multiple templates / merge and send | |
| `RecipientViewRequest` + `createRecipientView` | `getEmbeddedSignLink(documentId, signerEmail, ..., signLinkValidTill, redirectUrl)` | No `clientUserId` needed |
| `createSenderView` | `createEmbeddedRequestUrlDocument` (file) or `createEmbeddedRequestUrlTemplate` (template) | Returns `sendUrl` and `documentId`. Sender view settings: see below |
| `TemplatesApi.listTemplates` | `TemplateApi.listTemplates(page, ...)` | Paged; filters include template type, search key and labels |
| `EventNotification` / Connect | Webhooks (account level or app level) | HMAC header `X-BoldSign-Signature` |
| `accountId` on every call | Not used | Account comes from the API key or token |
| Send on behalf (JWT `sub` per user) | Sender identities plus `onBehalfOf` | |
| `customFields` | `metaData` (key-value) or `labels` | |
| `brandId` | `brandId` | |

### Tabs to form fields

| DocuSign tab | BoldSign `fieldType` | Notes |
| --- | --- | --- |
| `signHereTabs` | `Signature` | |
| `initialHereTabs` | `Initial` | |
| `dateSignedTabs` | `DateSigned` | |
| `textTabs` | `TextBox` | `tabLabel` to `id` |
| `checkboxTabs` | `CheckBox` | |
| `radioGroupTabs` | `RadioButton` | One field per option, shared `groupName` |
| `listTabs` | `Dropdown` | |
| `noteTabs` | `Label` | |
| `signerAttachmentTabs` | `Attachment` | |
| `emailTabs` | `TextBox` with `validationType: EmailAddress` | |
| `numberTabs` / `numericalTabs` | `TextBox` with `validationType: NumbersOnly` | |
| `dateTabs` | `EditableDate` | |
| `fullNameTabs` | `Label` prefilled with the name | |
| `companyTabs` | `Company` | |
| `titleTabs` | `Title` | |
| `formulaTabs` | `Formula` field with `formulaFieldSettings` (`formulaExpression`, `decimalPrecision`) | Beta in BoldSign. Fields are referenced by ID in brackets (`[Total] - [Deposit]`), with `+ - * /`, comparisons, `&&`, `\|\|` and the functions `If`, `Floor`, `Ceil`, `Year`, `Month`, `Day`, `Days`, `DateDiff`, `AddYears`, `AddMonths`, `AddDays`. There is no `Round`: use `decimalPrecision`. Check each DocuSign expression against this list and test it. If the value never changes while signing, a read-only `Label` with the value computed before sending is simpler |
| `drawTabs` | `Drawing` | |
| `approveTabs` | No equivalent | Handle in app logic |
| `declineTabs` | Built in | Signers can decline by default |
| `envelopeIdTabs` | `Label` | Or `hideDocumentId: false` |

### Embedded sending options (sender view settings)

| DocuSign (`EnvelopeViewRequest` / sender view settings) | BoldSign (`EmbeddedDocumentRequest`, `EmbeddedSendTemplateFormRequest`) |
| --- | --- |
| `returnUrl` | `redirectUrl` |
| Starting screen (`startingScreen`) | `sendViewOption`: `PreparePage` or `FillingPage`. Closest match; confirm the screen with the BoldSign docs |
| Show or hide header, back and send actions | `showToolbar`, `showSaveButton`, `showSendButton`, `showPreviewButton`, `showNavigationButtons`, `showTooltip` |
| Locale | `locale` |
| View URL lifetime | `sendLinkValidTill` |
| Locking what the sender can edit, and other settings | No equivalent shown in the SDK. Mark `TODO(boldsign-migration)` |

Field type spellings above match the Node, Python, Java and PHP SDKs (`TextBox`, `CheckBox`). The C# SDK uses the same spellings as enum members (`FieldType.TextBox`, `FieldType.CheckBox`), but `FormField` is built with constructor arguments (`type:`), not a `FieldType` property; follow `references/csharp.md` for C#.

## Behaviour differences to raise with the user

Always call these out, because they change how the app behaves:

1. **Asynchronous send.** `sendDocument` returns a `documentId` before processing finishes. Handle `SendFailed`.
2. **Emails for embedded signers.** DocuSign does not email recipients with `clientUserId`. BoldSign emails every signer unless `disableEmails: true` is set on the send (it applies to all recipients).
3. **Signing link lifetime.** DocuSign recipient view URLs last about 5 minutes and work once. BoldSign links last until `signLinkValidTill`. Generate them on demand anyway.
4. **Signing order is opt-in.** Set `enableSigningOrder: true`.
5. **Template roles are indexes.** Map each `roleName` to a `roleIndex`.
6. **Template creation is asynchronous.** Wait for `TemplateCreated`.
7. **Rate limits.** Use webhooks, not polling. See `references/rest-and-status.md`, which also shows how to read rate-limit headers in each SDK.
8. **Signing link right after a send.** The send is asynchronous. Called within a second or two of `sendDocument`, `getEmbeddedSignLink` (and `getProperties`) returns 403 `{"error":"Invalid Document ID"}`, even though the ID is right. Best: request the link after the `Sent` webhook (or handle `SendFailed`). If the flow must redirect immediately, retry 3 to 5 times, 2 to 3 seconds apart, on 400 or 403 only, then show a "still preparing" message. Opening the signing page too early can also make the signer see "This document's state has been modified" at Finish. Source: developers.boldsign.com/troubleshooting/integration-errors/
9. **In-person signing link.** Which email to pass to `getEmbeddedSignLink` for an in-person signer (host or signer) is not confirmed in this skill. Mark it `TODO(boldsign-migration)` and test it in a sandbox.

## Hard rules

- Never invent a BoldSign method, class or property. If the reference does not cover it, say so and point to https://developers.boldsign.com.
- Never hardcode API keys or webhook secrets. Read them from configuration or environment variables.
- Always verify the webhook signature before trusting a payload. In Python, Java and PHP use the SDK's `WebhookUtility`; hand-write the documented HMAC scheme (`t + "." + rawBody`, 300 s tolerance) only in C# and Node.js. See `references/webhooks.md`.
- Do not keep `accountId` parameters, DocuSign OAuth token refresh code or `clientUserId` once replaced, unless the app still uses DocuSign elsewhere.
- Mark anything with no direct equivalent with a `TODO(boldsign-migration):` comment and list it in the hand-over.
- Recommend running every flow in a BoldSign sandbox before going live.

## Files

- `references/csharp.md`, `nodejs.md`, `python.md`, `java.md`, `php.md`: side-by-side code per language
- `references/webhooks.md`: Connect to BoldSign webhooks, event map, signature check in every language
- `references/rest-and-status.md`: REST endpoints, statuses, rate limits, configuration
- `scripts/scan_docusign.py`: codebase scanner (Python 3.8+, no dependencies)
