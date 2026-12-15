# Node.js / TypeScript reference

| | DocuSign | BoldSign |
| --- | --- | --- |
| Package | `docusign-esign` | `boldsign` |
| Install | `npm install docusign-esign` | `npm install boldsign` |
| Import | `const docusign = require('docusign-esign')` | `import { DocumentApi, TemplateApi, ... } from 'boldsign'` |
| Main client | `docusign.EnvelopesApi` | `DocumentApi`, `TemplateApi`, `SenderIdentitiesApi` |

BoldSign SDK source and examples: https://github.com/boldsign/boldsign-node-sdk

Method names below are taken from the BoldSign Node SDK (v4). All BoldSign API methods are `async`.

## 1. Client setup

```js
// DocuSign
const docusign = require('docusign-esign');
const apiClient = new docusign.ApiClient();
apiClient.setBasePath('https://demo.docusign.net/restapi');
apiClient.addDefaultHeader('Authorization', 'Bearer ' + accessToken);
const envelopesApi = new docusign.EnvelopesApi(apiClient);
// accountId is passed to every call
```

```ts
// BoldSign
import { DocumentApi, TemplateApi } from 'boldsign';
// CommonJS: const { DocumentApi, TemplateApi } = require('boldsign');

const documentApi = new DocumentApi();               // default https://api.boldsign.com
// const documentApi = new DocumentApi('https://eu-api.boldsign.com'); // EU accounts
documentApi.setApiKey(process.env.BOLDSIGN_API_KEY!);

const templateApi = new TemplateApi();
templateApi.setApiKey(process.env.BOLDSIGN_API_KEY!);
// No accountId anywhere
```

Remove: JWT token request (`requestJWTUserToken`), token caching and refresh, `getUserInfo` for account and base path lookup, and every `accountId` argument.

## 2. Send an envelope

```js
// DocuSign
const doc = new docusign.Document();
doc.documentBase64 = fs.readFileSync('contract.pdf').toString('base64');
doc.name = 'Contract';
doc.fileExtension = 'pdf';
doc.documentId = '1';

const signHere = docusign.SignHere.constructFromObject({
  documentId: '1', pageNumber: '1', xPosition: '100', yPosition: '200',
});
const dateSigned = docusign.DateSigned.constructFromObject({
  documentId: '1', pageNumber: '1', xPosition: '300', yPosition: '200',
});
const company = docusign.Text.constructFromObject({
  documentId: '1', pageNumber: '1', xPosition: '100', yPosition: '300',
  tabLabel: 'company_name', required: 'true',
});

const signer = docusign.Signer.constructFromObject({
  email: 'john@example.com', name: 'John Doe', recipientId: '1', routingOrder: '1',
  tabs: docusign.Tabs.constructFromObject({
    signHereTabs: [signHere], dateSignedTabs: [dateSigned], textTabs: [company],
  }),
});
const cc = docusign.CarbonCopy.constructFromObject({
  email: 'manager@example.com', name: 'Manager', recipientId: '2', routingOrder: '2',
});

const env = new docusign.EnvelopeDefinition();
env.emailSubject = 'Please sign this document';
env.emailBlurb = 'Please review and sign.';
env.documents = [doc];
env.recipients = docusign.Recipients.constructFromObject({ signers: [signer], carbonCopies: [cc] });
env.status = 'sent';

const results = await envelopesApi.createEnvelope(accountId, { envelopeDefinition: env });
console.log(results.envelopeId);
```

```ts
// BoldSign
import * as fs from 'fs';
import { DocumentApi, DocumentSigner, DocumentCC, FormField, Rectangle, SendForSign } from 'boldsign';

function field(type: FormField.FieldTypeEnum, x: number, y: number, w: number, h: number, id?: string, required = true) {
  const f = new FormField();
  f.fieldType = type;
  f.pageNumber = 1;                       // number, not string
  const b = new Rectangle();
  b.x = x; b.y = y; b.width = w; b.height = h;  // width and height are required
  f.bounds = b;
  f.isRequired = required;
  if (id) f.id = id;                      // DocuSign tabLabel
  return f;
}

const signer = new DocumentSigner();
signer.name = 'John Doe';
signer.emailAddress = 'john@example.com';
signer.signerType = DocumentSigner.SignerTypeEnum.Signer;
signer.signerOrder = 1;
signer.formFields = [
  field(FormField.FieldTypeEnum.Signature, 100, 200, 200, 50),
  field(FormField.FieldTypeEnum.DateSigned, 300, 200, 150, 30),
  field(FormField.FieldTypeEnum.TextBox, 100, 300, 200, 30, 'company_name'),
];

const cc = new DocumentCC();
cc.emailAddress = 'manager@example.com';

const sendForSign = new SendForSign();
sendForSign.title = 'Please sign this document';      // emailSubject
sendForSign.message = 'Please review and sign.';      // emailBlurb
sendForSign.signers = [signer];
sendForSign.cc = [cc];
sendForSign.files = [fs.createReadStream('contract.pdf')]; // or sendForSign.fileUrls = ['https://...']

const created = await documentApi.sendDocument(sendForSign);
console.log(created.documentId);
// Send completes asynchronously: listen for Sent / SendFailed webhooks
```

Anchor tabs become **text tags**. In the document, replace each DocuSign anchor string (for example `/sn1/`) with a BoldSign text tag, then turn text tags on for the send. If you cannot edit the document, convert the anchors to fixed coordinates instead (`FormField` with `bounds`), and mark the coordinates `TODO(boldsign-migration)` until someone checks them against the real document.

DocuSign anchor offsets (`anchorXOffset`, `anchorYOffset`) have no field in the tag itself: place the tag where the field should start. `TextTagDefinition` (sent in the text tag definitions list) has an `offset` setting; check the docs for how a document tag refers to a definition before relying on it.

```ts
// BoldSign: anchor tabs to text tags
import { SendForSign } from 'boldsign';

// Text tag syntax, typed into the document: {{field type|signer index|required|label|field id}}
//   {{sign|1}}   signature for signer 1
//   {{init|1}}   initials for signer 1
//   {{date|1}}   date signed for signer 1
//   {{text|1}}   text box for signer 1
//   {{sign|1|*}} add * as the third part to make a field required
// The signer index is the 1-based position in the signers list.
// Full syntax: https://developers.boldsign.com/documents/text-tags/
const tagged = new SendForSign();
tagged.useTextTags = true;
```

## 3. Recipients, in-person signers and routing order

```js
// DocuSign
const inPerson = docusign.InPersonSigner.constructFromObject({
  hostEmail: 'agent@yourco.com', hostName: 'Agent',
  signerName: 'Walk-in Customer', signerEmail: 'customer@example.com',
  recipientId: '3', routingOrder: '2',
  tabs: docusign.Tabs.constructFromObject({ signHereTabs: [signHere2] }),
});
env.recipients = docusign.Recipients.constructFromObject({
  signers: [signer], inPersonSigners: [inPerson],
});
```

```ts
// BoldSign
const inPerson = new DocumentSigner();
inPerson.name = 'Walk-in Customer';                   // signerName
inPerson.emailAddress = 'customer@example.com';       // signerEmail
inPerson.signerType = DocumentSigner.SignerTypeEnum.InPersonSigner;
inPerson.hostEmail = 'agent@yourco.com';              // hostEmail: a user in your BoldSign organization
inPerson.signerOrder = 2;                             // routingOrder
inPerson.formFields = [field(FormField.FieldTypeEnum.Signature, 100, 500, 200, 50)];

sendForSign.signers = [signer, inPerson];
sendForSign.enableSigningOrder = true;                // required, or BoldSign signs in parallel
```

Certified delivery: `signerType = DocumentSigner.SignerTypeEnum.Reviewer`.
Access code: `signer.authenticationType = DocumentSigner.AuthenticationTypeEnum.AccessCode; signer.authenticationCode = '12345';`
SMS / phone auth: `AuthenticationTypeEnum.Smsotp` with `signer.phoneNumber`.
Email OTP: `AuthenticationTypeEnum.EmailOtp`. ID verification: `AuthenticationTypeEnum.IdVerification`.

## 4. Templates (TemplateRole)

```js
// DocuSign
const role = docusign.TemplateRole.constructFromObject({
  email: 'john@example.com', name: 'John Doe', roleName: 'Employee',
  clientUserId: '1001',                     // only for embedded signing
  tabs: docusign.Tabs.constructFromObject({
    textTabs: [docusign.Text.constructFromObject({ tabLabel: 'salary', value: '90000' })],
  }),
});
const env = new docusign.EnvelopeDefinition();
env.templateId = 'DS_TEMPLATE_ID';
env.templateRoles = [role];
env.status = 'sent';
await envelopesApi.createEnvelope(accountId, { envelopeDefinition: env });
```

```ts
// BoldSign
import { TemplateApi, Role, ExistingFormField, SendForSignFromTemplateForm, DocumentCC } from 'boldsign';

// 1. Map DocuSign roleName to BoldSign roleIndex once (cache the result)
async function roleIndexFor(templateId: string, roleName: string): Promise<number> {
  const props = await templateApi.getProperties(templateId);
  const match = (props.roles ?? []).find(r => r.name?.toLowerCase() === roleName.toLowerCase());
  if (!match?.index) throw new Error(`Role "${roleName}" not found in template ${templateId}`);
  return match.index;
}

// 2. Build the role
const role = new Role();
role.roleIndex = await roleIndexFor('BS_TEMPLATE_ID', 'Employee');
role.signerName = 'John Doe';
role.signerEmail = 'john@example.com';
role.signerType = Role.SignerTypeEnum.Signer;

const salary = new ExistingFormField();          // TemplateRole.tabs prefill
salary.id = 'salary';                            // the field ID in the BoldSign template
salary.value = '90000';
role.existingFormFields = [salary];

// 3. Send
const form = new SendForSignFromTemplateForm();
form.title = 'Offer letter';
const formCc = new DocumentCC();                 // DocuSign CarbonCopy on a template send
formCc.emailAddress = 'manager@example.com';
form.cc = [formCc];
form.roles = [role];
const created = await templateApi.sendUsingTemplate('BS_TEMPLATE_ID', form);
console.log(created.documentId);
```

`clientUserId` has no equivalent: after the send, call `getEmbeddedSignLink` for that signer (section 5).
Composite templates: see `examples/templateSendDocumentUsingMultipleTemplate.ts` and `templateMergeAndSend` in the SDK repo.

## 5. Embedded signing (RecipientViewRequest)

```js
// DocuSign
const viewRequest = docusign.RecipientViewRequest.constructFromObject({
  returnUrl: 'https://yourapp.com/signed',
  authenticationMethod: 'none',
  email: 'john@example.com', userName: 'John Doe', clientUserId: '1001',
});
const view = await envelopesApi.createRecipientView(accountId, envelopeId, { recipientViewRequest: viewRequest });
res.redirect(view.url);   // valid ~5 minutes, single use
```

```ts
// BoldSign
const validTill = new Date(Date.now() + 30 * 60 * 1000);   // choose the lifetime
const link = await documentApi.getEmbeddedSignLink(
  documentId,
  'john@example.com',       // signerEmail (replaces email + userName + clientUserId)
  undefined,                // countryCode  (for SMS-delivery signers)
  undefined,                // phoneNumber  (for SMS-delivery signers)
  validTill,                // signLinkValidTill
  'https://yourapp.com/signed', // redirectUrl (returnUrl)
);
res.redirect(link.signLink!);
```

`RecipientViewRequest` field map: `returnUrl` to `redirectUrl`; `email`, `userName`, `clientUserId` to `signerEmail`; `authenticationMethod`, `pingUrl`, `frameAncestors`, `messageOrigins` have no equivalent (iframes work without allow-listing). DocuSign does not email embedded recipients; set `sendForSign.disableEmails = true` if BoldSign should not email them either (applies to every recipient on the document).

## 6. Embedded sending and drafts (createSenderView, status "created")

```js
// DocuSign
env.status = 'created';
const draft = await envelopesApi.createEnvelope(accountId, { envelopeDefinition: env });
const sender = await envelopesApi.createSenderView(accountId, draft.envelopeId,
  { envelopeViewRequest: { returnUrl: 'https://yourapp.com/sent' } }); // older SDKs: returnUrlRequest
```

```ts
// BoldSign
import { EmbeddedDocumentRequest, DocumentCC } from 'boldsign';

const req = new EmbeddedDocumentRequest();
req.title = 'Contract';
req.signers = [signer];
const draftCc = new DocumentCC();                // CC works on embedded sends too
draftCc.emailAddress = 'manager@example.com';
req.cc = [draftCc];
req.enableSigningOrder = true;                   // when signers have signerOrder
req.useTextTags = true;                          // when the file carries text tags
req.files = [fs.createReadStream('contract.pdf')];
req.redirectUrl = 'https://yourapp.com/sent';
req.showToolbar = true;
req.showSaveButton = true;      // lets the sender save a draft
req.showSendButton = true;
const { sendUrl, documentId } = await documentApi.createEmbeddedRequestUrlDocument(req);

// Later, send a saved draft without the UI:
await documentApi.draftSend(documentId!);
```

### Draft from a template (envelope with `templateId` and status `"created"`)

When the DocuSign draft was built from a template (`templateId` + `templateRoles`), use the template version of the call. It creates a **Draft** document from the BoldSign template and returns the sender URL. Do not call `sendUsingTemplate`.

```ts
// BoldSign: draft from a template
import { EmbeddedSendTemplateFormRequest, Role, DocumentCC } from 'boldsign';

const role = new Role();
role.roleIndex = await roleIndexFor('BS_TEMPLATE_ID', 'Employee');   // see section 4
role.signerName = 'John Doe';
role.signerEmail = 'john@example.com';

const req = new EmbeddedSendTemplateFormRequest();
req.title = 'Contract';
req.roles = [role];
const templateCc = new DocumentCC();
templateCc.emailAddress = 'manager@example.com';
req.cc = [templateCc];
req.redirectUrl = 'https://yourapp.com/sent';
req.showToolbar = true;
req.showSaveButton = true;      // lets the sender save a draft
req.showSendButton = true;
const { sendUrl, documentId } = await templateApi.createEmbeddedRequestUrlTemplate('BS_TEMPLATE_ID', req);

// Later, send the saved draft without the UI:
await documentApi.draftSend(documentId!);
```

## 7. Status, download, list

```js
// DocuSign
const env = await envelopesApi.getEnvelope(accountId, envelopeId);
const pdf = await envelopesApi.getDocument(accountId, envelopeId, 'combined');
const cert = await envelopesApi.getDocument(accountId, envelopeId, 'certificate');
const list = await envelopesApi.listStatusChanges(accountId, { fromDate: '2026-01-01', status: 'completed' });
```

```ts
// BoldSign
const props = await documentApi.getProperties(documentId);        // props.status
const pdf = await documentApi.downloadDocument(documentId);       // signed PDF (Buffer)
const audit = await documentApi.downloadAuditLog(documentId);     // audit trail (certificate)
const list = await documentApi.listDocuments(
  1, undefined, undefined, undefined, undefined, 50, new Date('2026-01-01'), ['Completed'],
); // page, sentBy, recipients, transmitType, dateFilterType, pageSize, startDate, status
```

## 8. Remind, void, delete

```js
// DocuSign
await envelopesApi.update(accountId, envelopeId, { resendEnvelope: 'true' });
await envelopesApi.update(accountId, envelopeId, { envelope: { status: 'voided', voidedReason: 'Cancelled' } });
```

```ts
// BoldSign
import { ReminderMessage, RevokeDocument } from 'boldsign';

const reminder = new ReminderMessage();
reminder.message = 'Please sign the document';
await documentApi.remindDocument(documentId, ['john@example.com'], reminder);

const revoke = new RevokeDocument();
revoke.message = 'Cancelled';
await documentApi.revokeDocument(documentId, revoke);   // voided -> Revoked

await documentApi.deleteDocument(documentId);           // optional 2nd arg: deletePermanently
```

## 9. Send on behalf of another user

DocuSign impersonates each user with JWT (`sub` claim). BoldSign uses sender identities: create one per user with `SenderIdentitiesApi`, the user approves by email (`SenderIdentityVerified` webhook), then set `sendForSign.onBehalfOf = 'user@client.com'`.

## 10. Configuration

```bash
# Remove
DOCUSIGN_INTEGRATION_KEY=  DOCUSIGN_USER_ID=  DOCUSIGN_ACCOUNT_ID=  DOCUSIGN_PRIVATE_KEY=  DOCUSIGN_BASE_PATH=
# Add
BOLDSIGN_API_KEY=
BOLDSIGN_WEBHOOK_SECRET=
BOLDSIGN_BASE_URL=https://api.boldsign.com
```

Webhooks: see `webhooks.md`.
