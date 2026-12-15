# C# / .NET reference

Package: `BoldSign.Api` (NuGet). DocuSign package being replaced: `DocuSign.eSign`.

This file keeps the C# guidance from the original .NET skill, with corrections from the current BoldSign SDKs. Webhooks, status mapping and REST endpoints for every language are in `webhooks.md` and `rest-and-status.md`.

> SDK check: class, method and enum names in this file were checked against the source of the public C# SDK (`boldsign/api-csharp-sdk`, December 2026). The template role class is `Roles` (`Role` in the Node, Python, Java and PHP SDKs). Build `DocumentSigner` with `signerName:` and `signerEmail:`; the `name:` / `emailAddress:` constructor is marked `[Obsolete]`. The snippets have not been compiled.

| Scanner section | Heading in this file |
| --- | --- |
| 1. Client setup | Authentication Migration, SDK Installation Migration |
| 2. Send an envelope | Send Document Migration, Tab → Form Field Mapping |
| 3. Recipients | Recipient Type Migration, Sequential / Parallel Signing, Signer Authentication |
| 4. Templates | Template Migration |
| 5. Embedded signing | Embedded Signing Migration |
| 6. Embedded sending and drafts | Embedded Send (Sender View) Migration |
| 7. Status, download, list | Document Status, Download Signed Document, List / Search Documents |
| 8. Remind, void, delete | Remind / Void / Delete Migration |
| 10. Configuration | Configuration Migration |

### TemplateRole roleName to roleIndex

```csharp
// Look up the BoldSign role index for a DocuSign role name once, then cache it
var templateClient = new TemplateClient(apiClient);
var props = templateClient.GetProperties("BOLDSIGN_TEMPLATE_ID");
var index = props.Roles.First(r => string.Equals(r.Name, "Employee", StringComparison.OrdinalIgnoreCase)).Index;
```

## Authentication Migration

### Docusign: OAuth 2.0 (JWT or Authorization Code Grant)

```csharp
// Docusign: JWT or Auth Code flow required
// Every API call needs: accessToken + accountId + basePath
using DocuSign.eSign.Api;
using DocuSign.eSign.Client;

var apiClient = new ApiClient("https://demo.docusign.net/restapi");
apiClient.Configuration.DefaultHeader.Add("Authorization", "Bearer " + accessToken);
var envelopesApi = new EnvelopesApi(apiClient);

// accountId is required in EVERY API call
var result = envelopesApi.CreateEnvelope(accountId, envelopeDefinition);
```

### BoldSign: API Key (simplest) or OAuth 2.0

```csharp
// BoldSign: API Key auth (simplest for server-to-server)
using BoldSign.Api;
using BoldSign.Model;

var apiClient = new ApiClient("https://api.boldsign.com", "YOUR_API_KEY");
var documentClient = new DocumentClient(apiClient);

// No accountId needed; inferred from API key
var result = documentClient.SendDocument(sendForSign);
```

```csharp
// BoldSign: OAuth 2.0 (for user-delegated access)
var configuration = new Configuration();
configuration.SetBearerToken("your-oauth2-access-token");
var apiClient = new ApiClient(configuration);
var documentClient = new DocumentClient(apiClient);
```

### Key Authentication Differences

| Aspect | Docusign | BoldSign |
|---|---|---|
| Simplest auth | OAuth JWT (still complex) | API Key (single header) |
| Auth header | `Authorization: Bearer {token}` | `X-API-KEY: {key}` or `Authorization: Bearer {token}` |
| Account ID | Required in every API call | Not required (inferred from key/token) |
| Base URL (dev) | `https://demo.docusign.net/restapi` | `https://api.boldsign.com` (sandbox toggle in dashboard) |
| Base URL (prod) | `https://na1.docusign.net/restapi` (varies by region) | `https://api.boldsign.com` (US) / `https://eu-api.boldsign.com` (EU) |
| SDK package | `DocuSign.eSign` (NuGet) | `BoldSign.Api` (NuGet) |
| Token refresh | Developer manages refresh token rotation | API Key never expires; OAuth uses sliding refresh |

### Migration Action

1. Replace `Install-Package DocuSign.eSign` with `Install-Package BoldSign.Api`
2. Replace OAuth token management with a simple API key header (for server-to-server)
3. Remove all `accountId` parameters from API calls
4. Update base URL from Docusign endpoint to BoldSign endpoint

---

## SDK Installation Migration

### Docusign

```bash
# Docusign
dotnet add package DocuSign.eSign
# or
Install-Package DocuSign.eSign
```

### BoldSign

```bash
# BoldSign
dotnet add package BoldSign.Api
# or
Install-Package BoldSign.Api
```

**NuGet:** https://www.nuget.org/packages/BoldSign.Api
**SDK Docs:** https://developers.boldsign.com/sdks/dotnet-sdk/

---

## Send Document Migration

This is the most common operation. Docusign calls it "creating an envelope"; BoldSign calls it "sending a document."

### Docusign: Create and Send Envelope

```csharp
using DocuSign.eSign.Api;
using DocuSign.eSign.Client;
using DocuSign.eSign.Model;

// 1. Setup client
var apiClient = new ApiClient("https://demo.docusign.net/restapi");
apiClient.Configuration.DefaultHeader.Add("Authorization", "Bearer " + accessToken);
var envelopesApi = new EnvelopesApi(apiClient);

// 2. Create document
var doc = new Document
{
    DocumentBase64 = Convert.ToBase64String(File.ReadAllBytes("contract.pdf")),
    Name = "Contract.pdf",
    FileExtension = "pdf",
    DocumentId = "1"
};

// 3. Create signer with tabs
var signer = new Signer
{
    Email = "john@example.com",
    Name = "John Doe",
    RecipientId = "1",
    RoutingOrder = "1",
    ClientUserId = "1234",  // For embedded signing
    Tabs = new Tabs
    {
        SignHereTabs = new List<SignHere>
        {
            new SignHere
            {
                DocumentId = "1",
                PageNumber = "1",
                XPosition = "100",
                YPosition = "200"
            }
        },
        DateSignedTabs = new List<DateSigned>
        {
            new DateSigned
            {
                DocumentId = "1",
                PageNumber = "1",
                XPosition = "300",
                YPosition = "200"
            }
        },
        TextTabs = new List<Text>
        {
            new Text
            {
                DocumentId = "1",
                PageNumber = "1",
                XPosition = "100",
                YPosition = "300",
                TabLabel = "company_name",
                Required = "true"
            }
        }
    }
};

// 4. Add CC recipient
var cc = new CarbonCopy
{
    Email = "manager@example.com",
    Name = "Manager",
    RecipientId = "2",
    RoutingOrder = "2"
};

// 5. Build and send envelope
var envelopeDefinition = new EnvelopeDefinition
{
    EmailSubject = "Please sign this document",
    EmailBlurb = "Please review and sign.",
    Documents = new List<Document> { doc },
    Recipients = new Recipients
    {
        Signers = new List<Signer> { signer },
        CarbonCopies = new List<CarbonCopy> { cc }
    },
    Status = "sent"  // "sent" sends immediately; "created" saves as draft
};

var result = envelopesApi.CreateEnvelope(accountId, envelopeDefinition);
Console.WriteLine($"Envelope ID: {result.EnvelopeId}");
```

### BoldSign: Send Document (Equivalent)

```csharp
using BoldSign.Api;
using BoldSign.Model;

// 1. Setup client (much simpler)
var apiClient = new ApiClient("https://api.boldsign.com",
    Environment.GetEnvironmentVariable("BOLDSIGN_API_KEY"));
var documentClient = new DocumentClient(apiClient);

// 2. Load file as stream (not Base64)
using var fileStream = File.OpenRead("contract.pdf");
var documentFile = new DocumentFileStream
{
    ContentType = "application/pdf",
    FileData = fileStream,
    FileName = "contract.pdf"
};

// 3. Create form fields (equivalent to Docusign tabs)
// FormField has no parameterless constructor: pass values as named arguments.
// Always give `id:` (it picks the constructor overload and must be unique in the document).
var signatureField = new FormField(
    id: "sign_1",
    type: FieldType.Signature,
    pageNumber: 1,
    bounds: new Rectangle(x: 100, y: 200, width: 200, height: 50),
    isRequired: true);

var dateSignedField = new FormField(
    id: "date_signed_1",
    type: FieldType.DateSigned,
    pageNumber: 1,
    bounds: new Rectangle(x: 300, y: 200, width: 150, height: 30));

var textField = new FormField(
    id: "company_name",          // DocuSign tabLabel
    type: FieldType.TextBox,
    pageNumber: 1,
    bounds: new Rectangle(x: 100, y: 300, width: 200, height: 30),
    isRequired: true);

// 4. Create signer (with form fields attached to the signer)
var signer = new DocumentSigner(
    signerName: "John Doe",
    signerEmail: "john@example.com",
    signerType: SignerType.Signer,
    formFields: new List<FormField> { signatureField, dateSignedField, textField }
);


// 5. Build and send
var sendRequest = new SendForSign
{
    Title = "Please sign this document",
    Message = "Please review and sign.",
    Signers = new List<DocumentSigner> { signer },
    CC = new List<DocumentCC>() // Add CC (equivalent to Docusign CC recipient)
    {
        new DocumentCC(emailAddress: "manager@example.com"),
    },
    Files = new List<IDocumentFile> { documentFile },
    // ExpiryDays = 30,
    // EnableSigningOrder = true  // For sequential signing
};

var result = documentClient.SendDocument(sendRequest);
Console.WriteLine($"Document ID: {result.DocumentId}");
// NOTE: Document send is ASYNC: listen for Sent/SendFailed webhooks
```

### Key Differences When Sending

| Aspect | Docusign | BoldSign |
|---|---|---|
| File format | Base64 string in JSON | File stream (multipart/form-data) or FileUrl |
| Tabs/Fields | Attached to recipient's `Tabs` property | Attached to signer's `FormFields` list |
| Tab positioning | `XPosition`/`YPosition` (string) | `Bounds` rectangle (x, y, width, height) |
| CC recipients | Separate `CarbonCopy` recipient type | Separate `DocumentCC` recipient |
| Send status | `Status = "sent"` to send immediately | Sends immediately on API call (no draft by default) |
| Draft mode | `Status = "created"` | `CreateEmbeddedRequestUrl` (sender saves a draft) then `SendDocumentFromDraft(documentId)` to send it; status `Draft` |
| Document ID | String in response (`EnvelopeId`) | String in response (`DocumentId`) |
| Async behavior | Synchronous (envelope created on return) | **Asynchronous**: must listen for `Sent`/`SendFailed` webhook |
| Subject/Message | `EmailSubject` / `EmailBlurb` | `Title` / `Message` |

---

## Tab → Form Field Mapping (Detailed)

### Docusign Tab Types → BoldSign FieldType

| Docusign Tab | Docusign C# Class | BoldSign FieldType | BoldSign Notes |
|---|---|---|---|
| `signHereTabs` | `SignHere` | `FieldType.Signature` | Direct equivalent |
| `initialHereTabs` | `InitialHere` | `FieldType.Initial` | Direct equivalent |
| `dateSignedTabs` | `DateSigned` | `FieldType.DateSigned` | Auto-populated with sign date |
| `textTabs` | `Text` | `FieldType.TextBox` | Free-text input |
| `checkboxTabs` | `Checkbox` | `FieldType.CheckBox` | Direct equivalent |
| `radioGroupTabs` | `RadioGroup` | `FieldType.RadioButton` | Direct equivalent |
| `listTabs` | `List` | `FieldType.Dropdown` | Dropdown selection |
| `noteTabs` | `Note` | `FieldType.Label` | Read-only display text |
| `attachmentTabs` | `SignerAttachment` | `FieldType.Attachment` | Signer uploads file |
| `emailTabs` | `Email` | `FieldType.TextBox` | Use Textbox with validation |
| `fullNameTabs` | `FullName` | `FieldType.Label` | Pre-fill with signer's name |
| `companyTabs` | `Company` | `FieldType.Company` | Company field |
| `titleTabs` | `Title` | `FieldType.Title` | Title field |
| `numberTabs` | `ModelNumber` | `FieldType.TextBox` | Textbox (validate in app) |
| `dateTabs` | `ModelDate` | `FieldType.EditableDate` | Date picker |
| `formulaTabs` | `FormulaTab` | `FieldType.Formula` + `FormulaFieldSettings` | Rewrite the expression by hand (syntax differs). If the value never changes while signing, a read-only Label with a pre-calculated value is simpler |
| `approveTabs` | `Approve` | *(Not supported)* | Handle in app logic |
| `declineTabs` | `Decline` | *(Built-in)* | Signers can decline natively |
| `drawTabs` | `Draw` | `FieldType.Drawing` | Signer draws in the field |
| `envelopeIdTabs` | `EnvelopeId` | `FieldType.Label` | Pre-fill with DocumentId |

### Positioning Conversion

```csharp
// Docusign: separate X/Y position strings, tab on a specific document
var signHere = new SignHere
{
    DocumentId = "1",
    PageNumber = "1",
    XPosition = "100",
    YPosition = "200"
};

// BoldSign: Rectangle bounds with x, y, width, height (numbers, not strings)
var signatureField = new FormField(
    id: "sign_1",
    type: FieldType.Signature,
    pageNumber: 1,   // int, not string
    bounds: new Rectangle(x: 100, y: 200, width: 200, height: 50),
    isRequired: true);
```

### Anchor Tags / AutoPlace → Text Tags

```csharp
// Docusign: Anchor string for auto-placement
var signHere = new SignHere
{
    AnchorString = "/sig1/",
    AnchorXOffset = "20",
    AnchorYOffset = "10",
    AnchorUnits = "pixels"
};

// BoldSign: Text Tags (embed in document before upload)
// Syntax: {{*Field type*|*Signer Index*|*Required*|*Field label*|*Field ID*}}
// In your Word/PDF document, add invisible text:
//   {{sign|1}}    → Signature field for signer 1
//   {{init|1}}    → Initials field
//   {{date|1}}    → Date signed
//   {{text|1}}    → Text input
//   {{sign|1|*}}  → Add * as the third part to make the field required
// Send with UseTextTags = true. BoldSign converts these to real fields on upload.
// Reference: https://developers.boldsign.com/text-tags/introduction/
```

---

## Recipient Type Migration

### Docusign Recipient Types → BoldSign Signer Types

```csharp
// Docusign: Multiple recipient types in separate lists
var recipients = new Recipients
{
    Signers = new List<Signer>
    {
        new Signer { Email = "signer@example.com", Name = "Signer",
                     RecipientId = "1", RoutingOrder = "1" }
    },
    CarbonCopies = new List<CarbonCopy>
    {
        new CarbonCopy { Email = "cc@example.com", Name = "CC Person",
                         RecipientId = "2", RoutingOrder = "2" }
    },
    InPersonSigners = new List<InPersonSigner>
    {
        new InPersonSigner { HostEmail = "host@example.com", HostName = "Host",
                             SignerName = "In-Person Signer",
                             RecipientId = "3", RoutingOrder = "3" }
    }
};
```

```csharp
// BoldSign: Unified signer list with SignerType enum
var signers = new List<DocumentSigner>
{
    new DocumentSigner(
        signerName: "Signer",
        signerEmail: "signer@example.com",
        signerType: SignerType.Signer,
        signerOrder: 1,
        formFields: new List<FormField> { signatureField }
    ),
    new DocumentSigner(
        signerName: "In-Person Signer",
        signerEmail: "inperson@example.com",
        signerType: SignerType.InPersonSigner,
        signerOrder: 3,
        hostEmail: "host@example.com",   // DocuSign InPersonSigner.HostEmail
        formFields: new List<FormField> { signatureField2 }
    )
};
```

| Docusign Recipient | BoldSign SignerType | Notes |
|---|---|---|
| `Signer` | `SignerType.Signer` | Direct equivalent |
| `CarbonCopy` | Separate `DocumentCC` recipient | Receives copy, no action |
| `InPersonSigner` | `SignerType.InPersonSigner` + `HostEmail` | Map `HostEmail` to `HostEmail`, `SignerName` to `name`, `SignerEmail` to `emailAddress` |
| `CertifiedDelivery` | `SignerType.Reviewer` | Closest equivalent: reviewer must open the document, signs nothing |
| `Editor` | *(Not supported)* | Not available in BoldSign |
| `Agent` | *(Not supported)* | Not available in BoldSign |
| `Intermediary` | *(Not supported)* | Not available in BoldSign |
| `Witness` | *(Not supported)* | Not available in BoldSign |

---

## Sequential / Parallel Signing Migration

### Docusign: Routing Order

```csharp
// Docusign: routingOrder determines signing sequence
var signer1 = new Signer { RoutingOrder = "1", /* ... */ };
var signer2 = new Signer { RoutingOrder = "2", /* ... */ };
// Docusign always enforces routing order when set
```

### BoldSign: Signer Order + EnableSigningOrder

```csharp
// BoldSign: Must explicitly enable signing order
var signer1 = new DocumentSigner(
    signerName: "First Signer",
    signerEmail: "first@example.com",
    signerType: SignerType.Signer,
    signerOrder: 1,
    formFields: new List<FormField> { field1 }
);

var signer2 = new DocumentSigner(
    signerName: "Second Signer",
    signerEmail: "second@example.com",
    signerType: SignerType.Signer,
    signerOrder: 2,
    formFields: new List<FormField> { field2 }
);

var sendRequest = new SendForSign
{
    Title = "Sequential Contract",
    Signers = new List<DocumentSigner> { signer1, signer2 },
    Files = new List<IDocumentFile> { documentFile },
    EnableSigningOrder = true  // REQUIRED for sequential signing
    // Set to false (default) for parallel signing
};
```

---

## Embedded Signing Migration

### Docusign: CreateRecipientView

```csharp
// Docusign: Two-step process
// Step 1: Create envelope with clientUserId on signer
var signer = new Signer
{
    Email = "signer@example.com",
    Name = "John Doe",
    RecipientId = "1",
    RoutingOrder = "1",
    ClientUserId = "1234"  // Marks as embedded signer
};

var envelopeDefinition = new EnvelopeDefinition
{
    /* ... documents, recipients ... */
    Status = "sent"
};

var envelopesApi = new EnvelopesApi(apiClient);
var result = envelopesApi.CreateEnvelope(accountId, envelopeDefinition);
string envelopeId = result.EnvelopeId;

// Step 2: Generate signing URL
var recipientViewRequest = new RecipientViewRequest
{
    AuthenticationMethod = "none",
    ClientUserId = "1234",    // Must match
    UserName = "John Doe",    // Must match
    Email = "signer@example.com", // Must match
    ReturnUrl = "https://yourapp.com/signing-complete"
};

ViewUrl viewUrl = envelopesApi.CreateRecipientView(accountId, envelopeId, recipientViewRequest);
string signingUrl = viewUrl.Url;  // Expires in 5 minutes
```

### BoldSign: GetEmbeddedSignLink

```csharp
// BoldSign: Also two-step, but simpler
// Step 1: Send document normally
var signer = new DocumentSigner(
    signerName: "John Doe",
    signerEmail: "signer@example.com",
    signerType: SignerType.Signer,
    formFields: new List<FormField> { signatureField }
);

var sendRequest = new SendForSign
{
    Title = "Contract for Signing",
    Signers = new List<DocumentSigner> { signer },
    Files = new List<IDocumentFile> { documentFile }
};

var documentClient = new DocumentClient(apiClient);
var result = documentClient.SendDocument(sendRequest);
string documentId = result.DocumentId;

// Step 2: Generate embedded signing URL
var signLinkExpiry = DateTime.UtcNow.AddHours(24);
var signLinkResult = documentClient.GetEmbeddedSignLink(
    documentId: documentId,
    signerEmail: "signer@example.com",
    signLinkValidTill: signLinkExpiry,
    redirectUrl: "https://yourapp.com/signing-complete"
);

string signingUrl = signLinkResult.SignLink;
// Embed in <iframe> or redirect user to this URL
```

> Email behaviour: DocuSign does not email a recipient that has `ClientUserId`. BoldSign emails every signer unless `DisableEmails = true` is set on the send request (applies to all recipients). Set it when the app signs everyone in-app.

### Key Embedded Signing Differences

| Aspect | Docusign | BoldSign |
|---|---|---|
| Embedded marker | `ClientUserId` on signer (required) | No special marker needed |
| URL generation | `CreateRecipientView` with matching name/email/clientUserId | `GetEmbeddedSignLink` with documentId + signerEmail |
| URL expiry | 5 minutes (default) | Configurable via `SignLinkValidTill` |
| Match requirements | userName + email + clientUserId must all match exactly | signerEmail must match |
| Redirect | `ReturnUrl` in RecipientViewRequest | `RedirectUrl` parameter |
| iFrame support | Supported (with FrameAncestors) | Supported natively |

---

## Embedded Send (Sender View) Migration

### Docusign: CreateSenderView

```csharp
// Docusign: Create draft envelope, then get sender view
envelopeDefinition.Status = "created";  // Draft
var result = envelopesApi.CreateEnvelope(accountId, envelopeDefinition);

var senderViewRequest = new ReturnUrlRequest
{
    ReturnUrl = "https://yourapp.com/send-complete"
};

ViewUrl senderView = envelopesApi.CreateSenderView(accountId, result.EnvelopeId, senderViewRequest);
string senderUrl = senderView.Url;
```

### BoldSign: CreateEmbeddedRequestUrl

```csharp
// BoldSign: Create embedded send request
var signer = new DocumentSigner(
    signerName: "Signer",
    signerEmail: "signer@example.com",
    signerType: SignerType.Signer
);

var embeddedRequest = new EmbeddedDocumentRequest
{
    Title = "Contract",
    Signers = new List<DocumentSigner> { signer },
    Files = new List<IDocumentFile> { documentFile },
    ShowToolbar = true,
    ShowSaveButton = true,
    ShowSendButton = true,
    ShowNavigationButtons = true,
    RedirectUrl = new Uri("https://yourapp.com/send-complete")   // Uri, not string
};

var result = documentClient.CreateEmbeddedRequestUrl(embeddedRequest);
string senderUrl = result.SendUrl.ToString();   // SendUrl is a Uri
string draftDocumentId = result.DocumentId;
// Embed in <iframe>
```

### Draft from a template

When the DocuSign draft was built from a template (`TemplateId` + `TemplateRoles`), create the draft from the BoldSign template instead. This is `POST /v1/template/createEmbeddedRequestUrl`. In C# call `templateClient.CreateEmbeddedRequestUrl(...)` (or `CreateEmbeddedRequestUrlAsync`) with an `EmbeddedTemplateRequest`, which takes `TemplateId` and `Roles` (see Template Migration for the role index lookup) plus the sender view settings. It returns `EmbeddedSendCreated` with `SendUrl` and `DocumentId`. The Node, Python, Java and PHP SDKs call this `createEmbeddedRequestUrlTemplate` with an `EmbeddedSendTemplateFormRequest`. Send the saved draft later with `documentClient.SendDocumentFromDraft(documentId)` (the other SDKs call it `draftSend`).

---

## Template Migration

### Docusign: Create Envelope from Template

```csharp
// Docusign: Use template with role-based recipients
var templateRole = new TemplateRole
{
    Email = "signer@example.com",
    Name = "John Doe",
    RoleName = "Signer"  // Must match template role name
};

var envelopeDefinition = new EnvelopeDefinition
{
    TemplateId = "DOCUSIGN_TEMPLATE_ID",
    TemplateRoles = new List<TemplateRole> { templateRole },
    Status = "sent"
};

var result = envelopesApi.CreateEnvelope(accountId, envelopeDefinition);
```

### BoldSign: Send from Template

```csharp
// BoldSign: Use template with role-indexed recipients
var templateClient = new TemplateClient(apiClient);

var role = new Roles
{
    RoleIndex = 1,   // Index-based (1, 2, 3...), not name-based
    SignerName = "John Doe",
    SignerEmail = "signer@example.com"
};

var sendRequest = new SendForSignFromTemplate
{
    TemplateId = "BOLDSIGN_TEMPLATE_ID",
    Title = "Contract from Template",
    Roles = new List<Roles> { role }
};

var result = templateClient.SendUsingTemplate(sendRequest);
Console.WriteLine($"Document ID: {result.DocumentId}");
```

### Key Template Differences

| Aspect | Docusign | BoldSign |
|---|---|---|
| Role mapping | By `RoleName` (string match) | By `RoleIndex` (integer, 1-based) |
| Template creation | Synchronous | **Asynchronous**: listen for `TemplateCreated` webhook |
| SDK class | `EnvelopesApi` with template parameters | Dedicated `TemplateClient` |
| Prefill fields | Via `TemplateRole.Tabs` | Via `Roles.FormFields` or prefill API |
| Bulk send | `BulkEnvelopes` endpoint | `POST /v1/template/bulkSend` |

---

## Document Status / Properties Migration

### Docusign: GetEnvelope

```csharp
// Docusign
var envelope = envelopesApi.GetEnvelope(accountId, envelopeId);
Console.WriteLine($"Status: {envelope.Status}");
// Statuses: created, sent, delivered, completed, declined, voided
```

### BoldSign: GetDocumentProperties

```csharp
// BoldSign
var details = documentClient.GetProperties(documentId);
Console.WriteLine($"Status: {details.Status}");
// Statuses: InProgress, Completed, Declined, Expired, Revoked, Draft, Scheduled
```

### Status Mapping

| Docusign Status | BoldSign Status | Notes |
|---|---|---|
| `created` | `Draft` | Created through an embedded request and saved; sent later with `SendDocumentFromDraft` |
| `sent` | `InProgress` | Document sent, awaiting signatures |
| `delivered` | `InProgress` | Viewed but not yet signed |
| `completed` | `Completed` | All signers finished |
| `declined` | `Declined` | Signer declined |
| `voided` | `Revoked` | Sender cancelled |
| *(No equivalent)* | `Expired` | Document expired |

---

## Download Signed Document Migration

### Docusign

```csharp
// Docusign: Download combined document
var documents = envelopesApi.GetDocument(accountId, envelopeId, "combined");
File.WriteAllBytes("signed-combined.pdf", documents);
```

### BoldSign

```csharp
// BoldSign: Download signed document
// Both calls return a Stream, not byte[]
using (var pdf = documentClient.DownloadDocument(documentId))
using (var file = File.Create("signed.pdf"))
    pdf.CopyTo(file);

// Download audit trail (Certificate of Completion equivalent)
using (var audit = documentClient.DownloadAuditLog(documentId))
using (var file = File.Create("audit-trail.pdf"))
    audit.CopyTo(file);
```

---

## List / Search Documents Migration

### Docusign: ListStatusChanges

```csharp
// Docusign: Search envelopes with filters
var options = new EnvelopesApi.ListStatusChangesOptions
{
    fromDate = DateTime.UtcNow.AddDays(-30).ToString("o"),
    status = "completed",
    include = "recipients"
};

var results = envelopesApi.ListStatusChanges(accountId, options);
foreach (var envelope in results.Envelopes)
{
    Console.WriteLine($"{envelope.EnvelopeId}: {envelope.Status}");
}
```

### BoldSign: ListDocuments

```csharp
// BoldSign: List documents with filters
var documents = documentClient.ListDocuments(
    page: 1,
    pageSize: 20
    // Additional filters available via query parameters
);

foreach (var doc in documents.Result)
{
    Console.WriteLine($"{doc.DocumentId}: {doc.Status}");
}
```

---

## Remind / Void / Delete Migration

### Docusign

```csharp
// Remind
envelopesApi.UpdateRecipients(accountId, envelopeId, /* resend reminder */);

// Void envelope
var voidRequest = new VoidEnvelopeRequest { VoidedReason = "No longer needed" };
envelopesApi.Update(accountId, envelopeId, new Envelope { Status = "voided", VoidedReason = "Cancelled" });

// Delete (purge)
envelopesApi.Update(accountId, envelopeId, new Envelope { PurgeState = "documents_and_metadata_queued" });
```

### BoldSign

```csharp
// Remind specific signer
documentClient.RemindDocument(
    documentId: documentId,
    receiverEmails: new List<string>
    {
        "signer@example.com"
    },
    reminderMessage: new ReminderMessage
    {
        Message = "Please sign the document"
    }
);

// Revoke (void) document
documentClient.RevokeDocument(
    documentId: documentId,
    revokeMessage: "This document is no longer required"
);

// Delete document
documentClient.DeleteDocument(documentId);
```

---

## Sender Identity / On-Behalf-Of Migration

### Docusign: Send on behalf of another user

```csharp
// Docusign: Requires OAuth with specific user's token
// Each user needs their own OAuth consent or JWT sub claim
// The authenticated user IS the sender
```

### BoldSign: Sender Identity (much simpler)

```csharp
// BoldSign: Register identity once, then use onBehalfOf
var senderIdentityClient = new SenderIdentityClient(apiClient);

// Step 1: Register tenant identity (one-time). BoldSign emails the user for approval.
senderIdentityClient.CreateSenderIdentity(new SenderIdentityRequest(
    name: "Acme Corp",
    email: "admin@acme.com",
    notificationSettings: new NotificationSettings()));

// Step 2 (only if needed): resend the approval email, or ask again after a decline
// senderIdentityClient.ResendInvitation("admin@acme.com");   // not approved yet
// senderIdentityClient.GetProperties(email: "admin@acme.com");  // check the approval status
// TODO(boldsign-migration): the C# SDK (BoldSign.Api 7.4.0) has no re-request call for a declined identity; use the REST API or the web app
// Tenant clicks Approve → SenderIdentityVerified webhook fires

// Step 3: Send on behalf of tenant
var sendRequest = new SendForSign
{
    OnBehalfOf = "admin@acme.com",  // ← key field
    Title = "Contract from Acme",
    Signers = new List<DocumentSigner> { signer },
    Files = new List<IDocumentFile> { documentFile }
};

documentClient.SendDocument(sendRequest);
```

---

## Signer Authentication Migration

### Docusign

```csharp
// Docusign: Access code on recipient
var signer = new Signer
{
    AccessCode = "12345",  // Signer must enter this code
    /* ... */
};

// Or phone authentication, ID verification, etc.
```

### BoldSign

```csharp
// BoldSign: Authentication options on signer
var signer = new DocumentSigner(
    signerName: "John Doe",
    signerEmail: "john@example.com",
    signerType: SignerType.Signer,
    authenticationType: AuthenticationType.AccessCode,
    formFields: new List<FormField> { signatureField }
);
// Also supports: EmailOTP, SMSOTP, IdVerification
```

| Docusign Auth | BoldSign Auth | Notes |
|---|---|---|
| Access Code | `AuthenticationType.AccessCode` | Direct equivalent |
| Phone Auth | `AuthenticationType.SMSOTP` | SMS OTP |
| *(No direct equivalent)* | `AuthenticationType.EmailOTP` | Email-based OTP |
| ID Verification | `AuthenticationType.IdVerification` | Passport/Gov ID |
| Knowledge-Based Auth | `AuthenticationType.KBA` | Present in the current SDK enums; confirm plan availability |

---

## Configuration Migration

### Docusign appsettings.json

```json
{
  "Docusign": {
    "IntegrationKey": "your-integration-key",
    "SecretKey": "your-secret-key",
    "UserId": "your-user-id-guid",
    "AccountId": "your-account-id",
    "AuthServer": "account-d.docusign.com",
    "BasePath": "https://demo.docusign.net/restapi",
    "PrivateKeyFile": "private.key"
  }
}
```

### BoldSign appsettings.json

```json
{
  "BoldSign": {
    "ApiKey": "your_api_key_here",
    "WebhookSecret": "your_webhook_secret_here",
    "BaseUrl": "https://api.boldsign.com"
  }
}
```

---

## Rate Limit Comparison

| Aspect | Docusign | BoldSign |
|---|---|---|
| Polling limit | Max once per 15 minutes | Use webhooks instead of polling |
| API burst limit | 10 requests per second (varies by plan) | Sandbox: 50 req/hour; Live: 2,000 req/hour |
| Rate limit scope | Per integration key | Per account (all keys combined) |
| Rate limit headers | `X-RateLimit-*` | `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` |
| Exceeded response | 429 Too Many Requests | 429 Too Many Requests + `Retry-After` header |

### Rate Limit Handler

```csharp
// BoldSign rate limit handling
public async Task<T> CallWithRetryAsync<T>(Func<Task<T>> fn, int maxRetries = 1)
{
    for (int attempt = 0; attempt <= maxRetries; attempt++)
    {
        try
        {
            return await fn();
        }
        catch (ApiException ex) when (ex.ErrorCode == 429)
        {
            if (attempt == maxRetries) throw;
            await Task.Delay(TimeSpan.FromSeconds(60));
        }
    }
    throw new Exception("Max retries exceeded");
}
```

---

