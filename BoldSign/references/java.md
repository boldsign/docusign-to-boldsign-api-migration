# Java reference

| | DocuSign | BoldSign |
| --- | --- | --- |
| Maven | `com.docusign:docusign-esign-java` | `com.boldsign:boldsign-java` |
| Packages | `com.docusign.esign.api`, `com.docusign.esign.client`, `com.docusign.esign.model` | `com.boldsign`, `com.boldsign.api`, `com.boldsign.model` |
| Main client | `EnvelopesApi` | `DocumentApi`, `TemplateApi`, `SenderIdentitiesApi` |

```xml
<!-- Replace the DocuSign dependency with -->
<dependency>
  <groupId>com.boldsign</groupId>
  <artifactId>boldsign-java</artifactId>
  <version>8.0.0</version> <!-- check Maven Central for the latest -->
</dependency>
```

BoldSign SDK source and examples: https://github.com/boldsign/boldsign-java-sdk

Enum constants are upper snake case (`FormField.FieldTypeEnum.TEXT_BOX`, `DocumentSigner.SignerTypeEnum.IN_PERSON_SIGNER`). Positions are `Float`. URLs are `java.net.URI`.

## 1. Client setup

```java
// DocuSign
import com.docusign.esign.api.EnvelopesApi;
import com.docusign.esign.client.ApiClient;

ApiClient apiClient = new ApiClient("https://demo.docusign.net/restapi");
apiClient.addDefaultHeader("Authorization", "Bearer " + accessToken);
EnvelopesApi envelopesApi = new EnvelopesApi(apiClient);
// accountId is passed to every call
```

```java
// BoldSign
import com.boldsign.ApiClient;
import com.boldsign.Configuration;
import com.boldsign.api.DocumentApi;
import com.boldsign.api.TemplateApi;

ApiClient apiClient = Configuration.getDefaultApiClient();
apiClient.setApiKey(System.getenv("BOLDSIGN_API_KEY"));
// apiClient.setBasePath("https://eu-api.boldsign.com");  // EU accounts
DocumentApi documentApi = new DocumentApi(apiClient);
TemplateApi templateApi = new TemplateApi(apiClient);
// No accountId anywhere
```

Remove: `requestJWTUserToken`, token caching and refresh, `getUserInfo` lookups, and every `accountId` argument.

## 2. Send an envelope

```java
// DocuSign
Document doc = new Document();
doc.setDocumentBase64(Base64.getEncoder().encodeToString(Files.readAllBytes(Paths.get("contract.pdf"))));
doc.setName("Contract");
doc.setFileExtension("pdf");
doc.setDocumentId("1");

SignHere signHere = new SignHere();
signHere.setDocumentId("1"); signHere.setPageNumber("1");
signHere.setXPosition("100"); signHere.setYPosition("200");

Text company = new Text();
company.setDocumentId("1"); company.setPageNumber("1");
company.setXPosition("100"); company.setYPosition("300");
company.setTabLabel("company_name"); company.setRequired("true");

Tabs tabs = new Tabs();
tabs.setSignHereTabs(Arrays.asList(signHere));
tabs.setTextTabs(Arrays.asList(company));

Signer signer = new Signer();
signer.setEmail("john@example.com"); signer.setName("John Doe");
signer.setRecipientId("1"); signer.setRoutingOrder("1");
signer.setTabs(tabs);

CarbonCopy cc = new CarbonCopy();
cc.setEmail("manager@example.com"); cc.setName("Manager");
cc.setRecipientId("2"); cc.setRoutingOrder("2");

Recipients recipients = new Recipients();
recipients.setSigners(Arrays.asList(signer));
recipients.setCarbonCopies(Arrays.asList(cc));

EnvelopeDefinition env = new EnvelopeDefinition();
env.setEmailSubject("Please sign this document");
env.setEmailBlurb("Please review and sign.");
env.setDocuments(Arrays.asList(doc));
env.setRecipients(recipients);
env.setStatus("sent");

EnvelopeSummary summary = envelopesApi.createEnvelope(accountId, env);
System.out.println(summary.getEnvelopeId());
```

```java
// BoldSign
import com.boldsign.model.*;
import java.io.File;
import java.util.*;

static FormField field(FormField.FieldTypeEnum type, float x, float y, float w, float h, String id) {
    FormField f = new FormField();
    f.setFieldType(type);
    f.setPageNumber(1);                                             // Integer, not String
    f.setBounds(new Rectangle().x(x).y(y).width(w).height(h));      // width/height required
    f.setIsRequired(true);
    if (id != null) f.setId(id);                                    // DocuSign tabLabel
    return f;
}

DocumentSigner signer = new DocumentSigner();
signer.setName("John Doe");
signer.setEmailAddress("john@example.com");
signer.setSignerType(DocumentSigner.SignerTypeEnum.SIGNER);
signer.setSignerOrder(1);
signer.setFormFields(Arrays.asList(
    field(FormField.FieldTypeEnum.SIGNATURE, 100f, 200f, 200f, 50f, null),
    field(FormField.FieldTypeEnum.DATE_SIGNED, 300f, 200f, 150f, 30f, null),
    field(FormField.FieldTypeEnum.TEXT_BOX, 100f, 300f, 200f, 30f, "company_name")));

DocumentCC cc = new DocumentCC();
cc.setEmailAddress("manager@example.com");

SendForSign sendForSign = new SendForSign();
sendForSign.setTitle("Please sign this document");     // emailSubject
sendForSign.setMessage("Please review and sign.");     // emailBlurb
sendForSign.setSigners(Arrays.asList(signer));
sendForSign.setCc(Arrays.asList(cc));
sendForSign.setFiles(Arrays.asList(new File("contract.pdf")));  // or setFileUrls(List<URI>)

DocumentCreated created = documentApi.sendDocument(sendForSign);
System.out.println(created.getDocumentId());
// Send completes asynchronously: listen for Sent / SendFailed webhooks
```

Anchor tabs become **text tags**. In the document, replace each DocuSign anchor string (for example `/sn1/`) with a BoldSign text tag, then turn text tags on for the send. If you cannot edit the document, convert the anchors to fixed coordinates instead (`FormField` with `bounds`), and mark the coordinates `TODO(boldsign-migration)` until someone checks them against the real document.

DocuSign anchor offsets (`anchorXOffset`, `anchorYOffset`) have no field in the tag itself: place the tag where the field should start. `TextTagDefinition` (sent in the text tag definitions list) has an `offset` setting; check the docs for how a document tag refers to a definition before relying on it.

```java
// BoldSign: anchor tabs to text tags
// Text tag syntax, typed into the document: {{field type|signer index|required|label|field id}}
//   {{sign|1}}   signature for signer 1
//   {{init|1}}   initials for signer 1
//   {{date|1}}   date signed for signer 1
//   {{text|1}}   text box for signer 1
//   {{sign|1|*}} add * as the third part to make a field required
// The signer index is the 1-based position in the signers list.
// Full syntax: https://developers.boldsign.com/documents/text-tags/
SendForSign tagged = new SendForSign();
tagged.setUseTextTags(true);
```

## 3. Recipients, in-person signers and routing order

```java
// DocuSign
InPersonSigner inPerson = new InPersonSigner();
inPerson.setHostEmail("agent@yourco.com"); inPerson.setHostName("Agent");
inPerson.setSignerName("Walk-in Customer"); inPerson.setSignerEmail("customer@example.com");
inPerson.setRecipientId("3"); inPerson.setRoutingOrder("2");
recipients.setInPersonSigners(Arrays.asList(inPerson));
```

```java
// BoldSign
DocumentSigner inPerson = new DocumentSigner();
inPerson.setName("Walk-in Customer");                    // signerName
inPerson.setEmailAddress("customer@example.com");        // signerEmail
inPerson.setSignerType(DocumentSigner.SignerTypeEnum.IN_PERSON_SIGNER);
inPerson.setHostEmail("agent@yourco.com");               // a user in your BoldSign organization
inPerson.setSignerOrder(2);                              // routingOrder
inPerson.setFormFields(Arrays.asList(field(FormField.FieldTypeEnum.SIGNATURE, 100f, 500f, 200f, 50f, null)));

sendForSign.setSigners(Arrays.asList(signer, inPerson));
sendForSign.setEnableSigningOrder(true);                 // required, or BoldSign signs in parallel
```

Certified delivery: `SignerTypeEnum.REVIEWER`.
Access code: `signer.setAuthenticationType(DocumentSigner.AuthenticationTypeEnum.ACCESS_CODE); signer.setAuthenticationCode("12345");`
SMS: `AuthenticationTypeEnum.SMSOTP` with `signer.setPhoneNumber(new PhoneNumber())` (set `countryCode` and `number`).
Email OTP: `EMAIL_OTP`. ID verification: `ID_VERIFICATION`.

## 4. Templates (TemplateRole)

```java
// DocuSign
TemplateRole role = new TemplateRole();
role.setEmail("john@example.com"); role.setName("John Doe"); role.setRoleName("Employee");
role.setClientUserId("1001");                         // only for embedded signing
Text salary = new Text(); salary.setTabLabel("salary"); salary.setValue("90000");
Tabs t = new Tabs(); t.setTextTabs(Arrays.asList(salary)); role.setTabs(t);

EnvelopeDefinition env = new EnvelopeDefinition();
env.setTemplateId("DS_TEMPLATE_ID");
env.setTemplateRoles(Arrays.asList(role));
env.setStatus("sent");
envelopesApi.createEnvelope(accountId, env);
```

```java
// BoldSign
private final Map<String, Integer> roleIndexCache = new HashMap<>();

int roleIndexFor(String templateId, String roleName) throws ApiException {
    String key = templateId + "|" + roleName.toLowerCase();
    Integer cached = roleIndexCache.get(key);
    if (cached != null) return cached;
    TemplateProperties props = templateApi.getProperties(templateId);
    for (Roles r : props.getRoles()) {
        if (r.getName() != null && r.getName().equalsIgnoreCase(roleName)) {
            roleIndexCache.put(key, r.getIndex());
            return r.getIndex();
        }
    }
    throw new IllegalArgumentException("Role \"" + roleName + "\" not found in template " + templateId);
}

Role role = new Role();
role.setRoleIndex(roleIndexFor("BS_TEMPLATE_ID", "Employee"));
role.setSignerName("John Doe");
role.setSignerEmail("john@example.com");
role.setSignerType(Role.SignerTypeEnum.SIGNER);

ExistingFormField salary = new ExistingFormField();     // TemplateRole tabs prefill
salary.setId("salary");
salary.setValue("90000");
role.setExistingFormFields(Arrays.asList(salary));

SendForSignFromTemplateForm form = new SendForSignFromTemplateForm();
form.setTitle("Offer letter");
DocumentCC formCc = new DocumentCC();              // DocuSign CarbonCopy on a template send
formCc.setEmailAddress("manager@example.com");
form.setCc(Arrays.asList(formCc));
form.setRoles(Arrays.asList(role));
DocumentCreated created = templateApi.sendUsingTemplate("BS_TEMPLATE_ID", form);
```

`clientUserId` has no equivalent: after the send, call `getEmbeddedSignLink` for that signer (section 5).
Composite templates: see `examples/TemplateSendDocumentUsingMultipleTemplate.java` and `TemplateMergeAndSendDocument.java`.

## 5. Embedded signing (RecipientViewRequest)

```java
// DocuSign
RecipientViewRequest viewRequest = new RecipientViewRequest();
viewRequest.setReturnUrl("https://yourapp.com/signed");
viewRequest.setAuthenticationMethod("none");
viewRequest.setEmail("john@example.com");
viewRequest.setUserName("John Doe");
viewRequest.setClientUserId("1001");
ViewUrl view = envelopesApi.createRecipientView(accountId, envelopeId, viewRequest);
// view.getUrl() valid ~5 minutes, single use
```

```java
// BoldSign
import java.net.URI;
import java.time.OffsetDateTime;

EmbeddedSigningLink link = documentApi.getEmbeddedSignLink(
    documentId,
    "john@example.com",                     // signerEmail (replaces email + userName + clientUserId)
    null,                                   // countryCode (SMS-delivery signers)
    null,                                   // phoneNumber (SMS-delivery signers)
    OffsetDateTime.now().plusMinutes(30),   // signLinkValidTill
    URI.create("https://yourapp.com/signed"));  // redirectUrl (returnUrl)
String url = link.getSignLink().toString();   // getSignLink() returns java.net.URI
```

DocuSign does not email embedded recipients; call `sendForSign.setDisableEmails(true)` if BoldSign should not email them either (applies to every recipient).

## 6. Embedded sending and drafts (createSenderView, status "created")

```java
// DocuSign
env.setStatus("created");
EnvelopeSummary draft = envelopesApi.createEnvelope(accountId, env);
EnvelopeViewRequest req = new EnvelopeViewRequest();     // older SDKs: ReturnUrlRequest
req.setReturnUrl("https://yourapp.com/sent");
ViewUrl senderView = envelopesApi.createSenderView(accountId, draft.getEnvelopeId(), req);
```

```java
// BoldSign
EmbeddedDocumentRequest req = new EmbeddedDocumentRequest();
req.setTitle("Contract");
DocumentCC draftCc = new DocumentCC();             // CC works on embedded sends too
draftCc.setEmailAddress("manager@example.com");
req.setCc(Arrays.asList(draftCc));
req.setEnableSigningOrder(true);                   // when signers have signerOrder
req.setUseTextTags(true);                          // when the file carries text tags
req.setSigners(Arrays.asList(signer));
req.setFiles(Arrays.asList(new File("contract.pdf")));
req.setRedirectUrl(URI.create("https://yourapp.com/sent"));
req.setShowToolbar(true);
req.setShowSaveButton(true);      // lets the sender save a draft
req.setShowSendButton(true);
EmbeddedSendCreated result = documentApi.createEmbeddedRequestUrlDocument(req);
String sendUrl = result.getSendUrl().toString();   // java.net.URI

// Later, send a saved draft without the UI:
documentApi.draftSend(result.getDocumentId());
```

### Draft from a template (envelope with `templateId` and status `"created"`)

When the DocuSign draft was built from a template (`templateId` + `templateRoles`), use the template version of the call. It creates a **Draft** document from the BoldSign template and returns the sender URL. Do not call `sendUsingTemplate`.

```java
// BoldSign: draft from a template
Role role = new Role();
role.setRoleIndex(roleIndexFor("BS_TEMPLATE_ID", "Employee"));   // see section 4
role.setSignerName("John Doe");
role.setSignerEmail("john@example.com");

EmbeddedSendTemplateFormRequest tReq = new EmbeddedSendTemplateFormRequest();
tReq.setTitle("Contract");
DocumentCC templateCc = new DocumentCC();
templateCc.setEmailAddress("manager@example.com");
tReq.setCc(Arrays.asList(templateCc));
tReq.setRoles(Arrays.asList(role));
tReq.setRedirectUrl(URI.create("https://yourapp.com/sent"));
tReq.setShowToolbar(true);
tReq.setShowSaveButton(true);      // lets the sender save a draft
tReq.setShowSendButton(true);
EmbeddedSendCreated tResult = templateApi.createEmbeddedRequestUrlTemplate("BS_TEMPLATE_ID", tReq);
String templateSendUrl = tResult.getSendUrl().toString();   // java.net.URI

// Later, send the saved draft without the UI:
documentApi.draftSend(tResult.getDocumentId());
```

## 7. Status, download, list

```java
// DocuSign
Envelope envelope = envelopesApi.getEnvelope(accountId, envelopeId);
byte[] pdf = envelopesApi.getDocument(accountId, envelopeId, "combined");
EnvelopesInformation changes = envelopesApi.listStatusChanges(accountId, options);
```

```java
// BoldSign
DocumentProperties props = documentApi.getProperties(documentId);       // props.getStatus()
File pdf = documentApi.downloadDocument(documentId, null, null);        // documentId, onBehalfOf, format
File audit = documentApi.downloadAuditLog(documentId, null);            // audit trail (certificate)
DocumentRecords records = documentApi.listDocuments(
    1, null, null, null, null, 50, null, Arrays.asList("Completed"), null, null, null, null, null);
// page, sentBy, recipients, transmitType, dateFilterType, pageSize, startDate, status, endDate, searchKey, labels, nextCursor, brandIds
```

## 8. Remind, void, delete

```java
// DocuSign
Envelope voided = new Envelope();
voided.setStatus("voided"); voided.setVoidedReason("Cancelled");
envelopesApi.update(accountId, envelopeId, voided);
```

```java
// BoldSign
ReminderMessage reminder = new ReminderMessage();
reminder.setMessage("Please sign the document");
documentApi.remindDocument(documentId, Arrays.asList("john@example.com"), reminder);

RevokeDocument revoke = new RevokeDocument();
revoke.setMessage("Cancelled");
documentApi.revokeDocument(documentId, revoke);          // voided -> Revoked

documentApi.deleteDocument(documentId, false);           // true to delete permanently
```

## 9. Send on behalf of another user

Replace per-user JWT impersonation with sender identities (`SenderIdentitiesApi`): create the identity, the user approves by email (`SenderIdentityVerified` webhook), then `sendForSign.setOnBehalfOf("user@client.com")`.

## 10. Configuration

Remove the DocuSign integration key, user ID, account ID, RSA private key and base path properties. Add `BOLDSIGN_API_KEY`, `BOLDSIGN_WEBHOOK_SECRET` and `BOLDSIGN_BASE_URL`.

Webhooks: see `webhooks.md`.
