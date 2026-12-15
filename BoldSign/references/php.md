# PHP reference

| | DocuSign | BoldSign |
| --- | --- | --- |
| Composer | `docusign/esign-client` | `boldsign/boldsign-php` |
| Install | `composer require docusign/esign-client` | `composer require boldsign/boldsign-php` |
| Namespaces | `DocuSign\eSign\Api`, `DocuSign\eSign\Client`, `DocuSign\eSign\Model` | `BoldSign`, `BoldSign\Api`, `BoldSign\Model` |
| Main client | `EnvelopesApi` | `DocumentApi`, `TemplateApi`, `SenderIdentitiesApi` |

BoldSign SDK source and examples: https://github.com/boldsign/boldsign-php-sdk

BoldSign API classes take the `Configuration` object directly. Enum values are plain strings (`'Signature'`, `'InPersonSigner'`), with constants such as `DocumentSigner::SIGNER_TYPE_IN_PERSON_SIGNER` also available.

## 1. Client setup

```php
// DocuSign
use DocuSign\eSign\Configuration;
use DocuSign\eSign\Client\ApiClient;
use DocuSign\eSign\Api\EnvelopesApi;

$config = new Configuration();
$config->setHost('https://demo.docusign.net/restapi');
$config->addDefaultHeader('Authorization', 'Bearer ' . $accessToken);
$envelopesApi = new EnvelopesApi(new ApiClient($config));
// $accountId is passed to every call
```

```php
// BoldSign
use BoldSign\Configuration;
use BoldSign\Api\DocumentApi;
use BoldSign\Api\TemplateApi;

$config = new Configuration();
$config->setApiKey(getenv('BOLDSIGN_API_KEY'));
// $config->setHost('https://eu-api.boldsign.com');   // EU accounts
$documentApi = new DocumentApi($config);
$templateApi = new TemplateApi($config);
// No $accountId anywhere
```

Remove: `requestJWTUserToken`, token caching and refresh, `getUserInfo` lookups, and every `$accountId` argument.

## 2. Send an envelope

```php
// DocuSign
use DocuSign\eSign\Model\{Document, Signer, CarbonCopy, SignHere, DateSigned, Text, Tabs, Recipients, EnvelopeDefinition};

$document = new Document([
    'document_base64' => base64_encode(file_get_contents('contract.pdf')),
    'name' => 'Contract', 'file_extension' => 'pdf', 'document_id' => '1',
]);
$signer = new Signer([
    'email' => 'john@example.com', 'name' => 'John Doe', 'recipient_id' => '1', 'routing_order' => '1',
    'tabs' => new Tabs([
        'sign_here_tabs' => [new SignHere(['document_id' => '1', 'page_number' => '1', 'x_position' => '100', 'y_position' => '200'])],
        'date_signed_tabs' => [new DateSigned(['document_id' => '1', 'page_number' => '1', 'x_position' => '300', 'y_position' => '200'])],
        'text_tabs' => [new Text(['document_id' => '1', 'page_number' => '1', 'x_position' => '100', 'y_position' => '300',
                                  'tab_label' => 'company_name', 'required' => 'true'])],
    ]),
]);
$cc = new CarbonCopy(['email' => 'manager@example.com', 'name' => 'Manager', 'recipient_id' => '2', 'routing_order' => '2']);

$envelopeDefinition = new EnvelopeDefinition([
    'email_subject' => 'Please sign this document',
    'email_blurb' => 'Please review and sign.',
    'documents' => [$document],
    'recipients' => new Recipients(['signers' => [$signer], 'carbon_copies' => [$cc]]),
    'status' => 'sent',
]);
$summary = $envelopesApi->createEnvelope($accountId, $envelopeDefinition);
echo $summary->getEnvelopeId();
```

```php
// BoldSign
use BoldSign\Model\{DocumentSigner, DocumentCC, FormField, Rectangle, SendForSign};

function bsField(string $type, float $x, float $y, float $w, float $h, ?string $id = null): FormField {
    $bounds = new Rectangle();
    $bounds->setX($x); $bounds->setY($y);
    $bounds->setWidth($w); $bounds->setHeight($h);   // width/height required

    $field = new FormField();
    $field->setFieldType($type);                     // 'Signature', 'DateSigned', 'TextBox', ...
    $field->setPageNumber(1);                        // int, not string
    $field->setBounds($bounds);
    $field->setIsRequired(true);
    if ($id !== null) { $field->setId($id); }        // DocuSign tab_label
    return $field;
}

$signer = new DocumentSigner();
$signer->setName('John Doe');
$signer->setEmailAddress('john@example.com');
$signer->setSignerType(DocumentSigner::SIGNER_TYPE_SIGNER);
$signer->setSignerOrder(1);
$signer->setFormFields([
    bsField('Signature', 100, 200, 200, 50),
    bsField('DateSigned', 300, 200, 150, 30),
    bsField('TextBox', 100, 300, 200, 30, 'company_name'),
]);

$cc = new DocumentCC();
$cc->setEmailAddress('manager@example.com');

$sendForSign = new SendForSign();
$sendForSign->setTitle('Please sign this document');     // email_subject
$sendForSign->setMessage('Please review and sign.');     // email_blurb
$sendForSign->setSigners([$signer]);
$sendForSign->setCc([$cc]);
$sendForSign->setFiles(['contract.pdf']);                 // file path(s); or setFileUrls([...])

$created = $documentApi->sendDocument($sendForSign);
echo $created->getDocumentId();
// Send completes asynchronously: listen for Sent / SendFailed webhooks
```

Anchor tabs become **text tags**. In the document, replace each DocuSign anchor string (for example `/sn1/`) with a BoldSign text tag, then turn text tags on for the send. If you cannot edit the document, convert the anchors to fixed coordinates instead (`FormField` with `bounds`), and mark the coordinates `TODO(boldsign-migration)` until someone checks them against the real document.

DocuSign anchor offsets (`anchorXOffset`, `anchorYOffset`) have no field in the tag itself: place the tag where the field should start. `TextTagDefinition` (sent in the text tag definitions list) has an `offset` setting; check the docs for how a document tag refers to a definition before relying on it.

```php
// BoldSign: anchor tabs to text tags
use BoldSign\Model\SendForSign;

// Text tag syntax, typed into the document: {{field type|signer index|required|label|field id}}
//   {{sign|1}}   signature for signer 1
//   {{init|1}}   initials for signer 1
//   {{date|1}}   date signed for signer 1
//   {{text|1}}   text box for signer 1
//   {{sign|1|*}} add * as the third part to make a field required
// The signer index is the 1-based position in the signers list.
// Full syntax: https://developers.boldsign.com/documents/text-tags/
$tagged = new SendForSign();
$tagged->setUseTextTags(true);
```

## 3. Recipients, in-person signers and routing order

```php
// DocuSign
use DocuSign\eSign\Model\InPersonSigner;

$inPerson = new InPersonSigner([
    'host_email' => 'agent@yourco.com', 'host_name' => 'Agent',
    'signer_name' => 'Walk-in Customer', 'signer_email' => 'customer@example.com',
    'recipient_id' => '3', 'routing_order' => '2',
]);
$recipients = new Recipients(['signers' => [$signer], 'in_person_signers' => [$inPerson]]);
```

```php
// BoldSign
$inPerson = new DocumentSigner();
$inPerson->setName('Walk-in Customer');                   // signer_name
$inPerson->setEmailAddress('customer@example.com');       // signer_email
$inPerson->setSignerType(DocumentSigner::SIGNER_TYPE_IN_PERSON_SIGNER);
$inPerson->setHostEmail('agent@yourco.com');              // a user in your BoldSign organization
$inPerson->setSignerOrder(2);                             // routing_order
$inPerson->setFormFields([bsField('Signature', 100, 500, 200, 50)]);

$sendForSign->setSigners([$signer, $inPerson]);
$sendForSign->setEnableSigningOrder(true);                // required, or BoldSign signs in parallel
```

Certified delivery: `DocumentSigner::SIGNER_TYPE_REVIEWER`.
Access code: `$signer->setAuthenticationType(DocumentSigner::AUTHENTICATION_TYPE_ACCESS_CODE); $signer->setAuthenticationCode('12345');`
SMS: `AUTHENTICATION_TYPE_SMSOTP` with `$signer->setPhoneNumber(...)` (a `BoldSign\Model\PhoneNumber` with country code and number).
Email OTP: `AUTHENTICATION_TYPE_EMAIL_OTP`. ID verification: `AUTHENTICATION_TYPE_ID_VERIFICATION`.

## 4. Templates (TemplateRole)

```php
// DocuSign
use DocuSign\eSign\Model\TemplateRole;

$role = new TemplateRole([
    'email' => 'john@example.com', 'name' => 'John Doe', 'role_name' => 'Employee',
    'client_user_id' => '1001',                         // only for embedded signing
    'tabs' => new Tabs(['text_tabs' => [new Text(['tab_label' => 'salary', 'value' => '90000'])]]),
]);
$envelopeDefinition = new EnvelopeDefinition([
    'template_id' => 'DS_TEMPLATE_ID', 'template_roles' => [$role], 'status' => 'sent',
]);
$envelopesApi->createEnvelope($accountId, $envelopeDefinition);
```

```php
// BoldSign
use BoldSign\Model\{Role, ExistingFormField, SendForSignFromTemplateForm};

function roleIndexFor(TemplateApi $templateApi, string $templateId, string $roleName): int {
    static $cache = [];
    $key = $templateId . '|' . strtolower($roleName);
    if (isset($cache[$key])) { return $cache[$key]; }
    $props = $templateApi->getProperties($templateId);
    foreach ($props->getRoles() ?? [] as $r) {
        if (strcasecmp((string) $r->getName(), $roleName) === 0) {
            return $cache[$key] = $r->getIndex();
        }
    }
    throw new InvalidArgumentException("Role \"$roleName\" not found in template $templateId");
}

$role = new Role();
$role->setRoleIndex(roleIndexFor($templateApi, 'BS_TEMPLATE_ID', 'Employee'));
$role->setSignerName('John Doe');
$role->setSignerEmail('john@example.com');
$role->setSignerType('Signer');

$salary = new ExistingFormField();                   // TemplateRole tabs prefill
$salary->setId('salary');
$salary->setValue('90000');
$role->setExistingFormFields([$salary]);

$form = new SendForSignFromTemplateForm();
$form->setTitle('Offer letter');
$formCc = new DocumentCC();                        // DocuSign CarbonCopy on a template send
$formCc->setEmailAddress('manager@example.com');
$form->setCc([$formCc]);
$form->setRoles([$role]);
$created = $templateApi->sendUsingTemplate('BS_TEMPLATE_ID', $form);
echo $created->getDocumentId();
```

`client_user_id` has no equivalent: after the send, call `getEmbeddedSignLink` for that signer (section 5).
Composite templates: see `examples/template_merge_and_send.php`.

## 5. Embedded signing (RecipientViewRequest)

```php
// DocuSign
use DocuSign\eSign\Model\RecipientViewRequest;

$viewRequest = new RecipientViewRequest([
    'return_url' => 'https://yourapp.com/signed', 'authentication_method' => 'none',
    'email' => 'john@example.com', 'user_name' => 'John Doe', 'client_user_id' => '1001',
]);
$view = $envelopesApi->createRecipientView($accountId, $envelopeId, $viewRequest);
header('Location: ' . $view->getUrl());   // valid ~5 minutes, single use
```

```php
// BoldSign
$link = $documentApi->getEmbeddedSignLink(
    $documentId,
    'john@example.com',                       // signer_email (replaces email + user_name + client_user_id)
    null,                                     // country_code (SMS-delivery signers)
    null,                                     // phone_number (SMS-delivery signers)
    new DateTime('+30 minutes'),              // sign_link_valid_till
    'https://yourapp.com/signed'              // redirect_url (return_url)
);
header('Location: ' . $link->getSignLink());
```

DocuSign does not email embedded recipients; call `$sendForSign->setDisableEmails(true)` if BoldSign should not email them either (applies to every recipient).

## 6. Embedded sending and drafts (createSenderView, status "created")

```php
// DocuSign
$envelopeDefinition->setStatus('created');
$draft = $envelopesApi->createEnvelope($accountId, $envelopeDefinition);
$senderView = $envelopesApi->createSenderView($accountId, $draft->getEnvelopeId(),
    new \DocuSign\eSign\Model\EnvelopeViewRequest(['return_url' => 'https://yourapp.com/sent'])); // older SDKs: ReturnUrlRequest
```

```php
// BoldSign
use BoldSign\Model\EmbeddedDocumentRequest;
use BoldSign\Model\DocumentCC;

$req = new EmbeddedDocumentRequest();
$req->setTitle('Contract');
$draftCc = new DocumentCC();                       // CC works on embedded sends too
$draftCc->setEmailAddress('manager@example.com');
$req->setCc([$draftCc]);
$req->setEnableSigningOrder(true);                 // when signers have signerOrder
$req->setUseTextTags(true);                        // when the file carries text tags
$req->setSigners([$signer]);
$req->setFiles(['contract.pdf']);
$req->setRedirectUrl('https://yourapp.com/sent');
$req->setShowToolbar(true);
$req->setShowSaveButton(true);      // lets the sender save a draft
$req->setShowSendButton(true);
$result = $documentApi->createEmbeddedRequestUrlDocument($req);
$sendUrl = $result->getSendUrl();

// Later, send a saved draft without the UI:
$documentApi->draftSend($result->getDocumentId());
```

### Draft from a template (envelope with `templateId` and status `"created"`)

When the DocuSign draft was built from a template (`templateId` + `templateRoles`), use the template version of the call. It creates a **Draft** document from the BoldSign template and returns the sender URL. Do not call `sendUsingTemplate`.

```php
// BoldSign: draft from a template
use BoldSign\Model\EmbeddedSendTemplateFormRequest;
use BoldSign\Model\DocumentCC;
use BoldSign\Model\Role;

$role = new Role();
$role->setRoleIndex(roleIndexFor($templateApi, 'BS_TEMPLATE_ID', 'Employee'));   // see section 4
$role->setSignerName('John Doe');
$role->setSignerEmail('john@example.com');

$tReq = new EmbeddedSendTemplateFormRequest();
$tReq->setTitle('Contract');
$templateCc = new DocumentCC();
$templateCc->setEmailAddress('manager@example.com');
$tReq->setCc([$templateCc]);
$tReq->setRoles([$role]);
$tReq->setRedirectUrl('https://yourapp.com/sent');
$tReq->setShowToolbar(true);
$tReq->setShowSaveButton(true);      // lets the sender save a draft
$tReq->setShowSendButton(true);
$tResult = $templateApi->createEmbeddedRequestUrlTemplate('BS_TEMPLATE_ID', $tReq);
$templateSendUrl = $tResult->getSendUrl();

// Later, send the saved draft without the UI:
$documentApi->draftSend($tResult->getDocumentId());
```

## 7. Status, download, list

```php
// DocuSign
$envelope = $envelopesApi->getEnvelope($accountId, $envelopeId);
$pdf = $envelopesApi->getDocument($accountId, 'combined', $envelopeId);
```

```php
// BoldSign
$props = $documentApi->getProperties($documentId);            // $props->getStatus()
$pdf = $documentApi->downloadDocument($documentId);           // signed PDF (SplFileObject)
$audit = $documentApi->downloadAuditLog($documentId);         // audit trail (certificate)
$records = $documentApi->listDocuments(1, null, null, null, null, 50, null, ['Completed']);
// page, sent_by, recipients, transmit_type, date_filter_type, page_size, start_date, status
```

## 8. Remind, void, delete

```php
// DocuSign
$envelopesApi->update($accountId, $envelopeId, new \DocuSign\eSign\Model\Envelope([
    'status' => 'voided', 'voided_reason' => 'Cancelled',
]));
```

```php
// BoldSign
use BoldSign\Model\{ReminderMessage, RevokeDocument};

$reminder = new ReminderMessage();
$reminder->setMessage('Please sign the document');
$documentApi->remindDocument($documentId, ['john@example.com'], $reminder);

$revoke = new RevokeDocument();
$revoke->setMessage('Cancelled');
$documentApi->revokeDocument($documentId, $revoke);      // voided -> Revoked

$documentApi->deleteDocument($documentId);               // second argument true to delete permanently
```

## 9. Send on behalf of another user

Replace per-user JWT impersonation with sender identities (`BoldSign\Api\SenderIdentitiesApi`): create the identity, the user approves by email (`SenderIdentityVerified` webhook), then `$sendForSign->setOnBehalfOf('user@client.com')`.

## 10. Configuration

Remove the DocuSign integration key, user ID, account ID, RSA private key and base path settings. Add `BOLDSIGN_API_KEY`, `BOLDSIGN_WEBHOOK_SECRET` and `BOLDSIGN_BASE_URL`.

Webhooks: see `webhooks.md`.
