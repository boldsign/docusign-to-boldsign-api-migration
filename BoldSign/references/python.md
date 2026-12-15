# Python reference

| | DocuSign | BoldSign |
| --- | --- | --- |
| Package | `docusign-esign` | `boldsign` |
| Install | `pip install docusign-esign` | `pip install boldsign` |
| Import | `from docusign_esign import ApiClient, EnvelopesApi, ...` | `import boldsign` |
| Main client | `EnvelopesApi` | `boldsign.DocumentApi`, `boldsign.TemplateApi`, `boldsign.SenderIdentitiesApi` |

BoldSign SDK source and examples: https://github.com/boldsign/boldsign-python-sdk

Models are Pydantic. Use snake_case field names (`email_address`, `signer_type`); camelCase aliases also work.

## 1. Client setup

```python
# DocuSign
from docusign_esign import ApiClient, EnvelopesApi

api_client = ApiClient()
api_client.host = "https://demo.docusign.net/restapi"
api_client.set_default_header("Authorization", f"Bearer {access_token}")
envelopes_api = EnvelopesApi(api_client)
# account_id is passed to every call
```

```python
# BoldSign
import os
import boldsign

configuration = boldsign.Configuration(
    api_key=os.environ["BOLDSIGN_API_KEY"],
    host=os.getenv("BOLDSIGN_BASE_URL", "https://api.boldsign.com"),  # EU: https://eu-api.boldsign.com
)

with boldsign.ApiClient(configuration) as api_client:
    document_api = boldsign.DocumentApi(api_client)
    template_api = boldsign.TemplateApi(api_client)
    # No account_id anywhere
```

Remove: `request_jwt_user_token`, token caching and refresh, `get_user_info` lookups for account and base path, and every `account_id` argument.

## 2. Send an envelope

```python
# DocuSign
import base64
from docusign_esign import (EnvelopeDefinition, Document, Signer, CarbonCopy,
                            SignHere, DateSigned, Text, Tabs, Recipients)

with open("contract.pdf", "rb") as f:
    doc_b64 = base64.b64encode(f.read()).decode("ascii")

document = Document(document_base64=doc_b64, name="Contract", file_extension="pdf", document_id="1")
signer = Signer(
    email="john@example.com", name="John Doe", recipient_id="1", routing_order="1",
    tabs=Tabs(
        sign_here_tabs=[SignHere(document_id="1", page_number="1", x_position="100", y_position="200")],
        date_signed_tabs=[DateSigned(document_id="1", page_number="1", x_position="300", y_position="200")],
        text_tabs=[Text(document_id="1", page_number="1", x_position="100", y_position="300",
                        tab_label="company_name", required="true")],
    ),
)
cc = CarbonCopy(email="manager@example.com", name="Manager", recipient_id="2", routing_order="2")

envelope_definition = EnvelopeDefinition(
    email_subject="Please sign this document",
    email_blurb="Please review and sign.",
    documents=[document],
    recipients=Recipients(signers=[signer], carbon_copies=[cc]),
    status="sent",
)
summary = envelopes_api.create_envelope(account_id, envelope_definition=envelope_definition)
print(summary.envelope_id)
```

```python
# BoldSign
def field(field_type, x, y, w, h, field_id=None, required=True):
    return boldsign.FormField(
        id=field_id,                      # DocuSign tab_label
        field_type=field_type,            # "Signature", "DateSigned", "TextBox", ...
        page_number=1,                    # int, not str
        bounds=boldsign.Rectangle(x=x, y=y, width=w, height=h),  # width/height required
        is_required=required,
    )

signer = boldsign.DocumentSigner(
    name="John Doe",
    email_address="john@example.com",
    signer_type="Signer",
    signer_order=1,
    form_fields=[
        field("Signature", 100, 200, 200, 50),
        field("DateSigned", 300, 200, 150, 30),
        field("TextBox", 100, 300, 200, 30, field_id="company_name"),
    ],
)

send_for_sign = boldsign.SendForSign(
    title="Please sign this document",       # email_subject
    message="Please review and sign.",       # email_blurb
    signers=[signer],
    cc=[boldsign.DocumentCC(email_address="manager@example.com")],
    files=["contract.pdf"],                  # path(s); or file_urls=["https://..."]
)

created = document_api.send_document(send_for_sign)
print(created.document_id)
# Send completes asynchronously: listen for Sent / SendFailed webhooks
```

Anchor tabs become **text tags**. In the document, replace each DocuSign anchor string (for example `/sn1/`) with a BoldSign text tag, then turn text tags on for the send. If you cannot edit the document, convert the anchors to fixed coordinates instead (`FormField` with `bounds`), and mark the coordinates `TODO(boldsign-migration)` until someone checks them against the real document.

DocuSign anchor offsets (`anchorXOffset`, `anchorYOffset`) have no field in the tag itself: place the tag where the field should start. `TextTagDefinition` (sent in the text tag definitions list) has an `offset` setting; check the docs for how a document tag refers to a definition before relying on it.

```python
# BoldSign: anchor tabs to text tags
# Text tag syntax, typed into the document: {{field type|signer index|required|label|field id}}
#   {{sign|1}}   signature for signer 1
#   {{init|1}}   initials for signer 1
#   {{date|1}}   date signed for signer 1
#   {{text|1}}   text box for signer 1
#   {{sign|1|*}} add * as the third part to make a field required
# The signer index is the 1-based position in the signers list.
# Full syntax: https:#developers.boldsign.com/documents/text-tags/
tagged = boldsign.SendForSign(title="Contract", use_text_tags=True)
```

## 3. Recipients, in-person signers and routing order

```python
# DocuSign
from docusign_esign import InPersonSigner

in_person = InPersonSigner(
    host_email="agent@yourco.com", host_name="Agent",
    signer_name="Walk-in Customer", signer_email="customer@example.com",
    recipient_id="3", routing_order="2",
    tabs=Tabs(sign_here_tabs=[SignHere(document_id="1", page_number="1", x_position="100", y_position="500")]),
)
envelope_definition.recipients = Recipients(signers=[signer], in_person_signers=[in_person])
```

```python
# BoldSign
in_person = boldsign.DocumentSigner(
    name="Walk-in Customer",                 # signer_name
    email_address="customer@example.com",    # signer_email
    signer_type="InPersonSigner",
    host_email="agent@yourco.com",           # a user in your BoldSign organization
    signer_order=2,                          # routing_order
    form_fields=[field("Signature", 100, 500, 200, 50)],
)

send_for_sign = boldsign.SendForSign(
    title="Contract", files=["contract.pdf"],
    signers=[signer, in_person],
    enable_signing_order=True,               # required, or BoldSign signs in parallel
)
```

Certified delivery: `signer_type="Reviewer"`.
Access code: `authentication_type="AccessCode", authentication_code="12345"`.
SMS: `authentication_type="SMSOTP"` with `phone_number=boldsign.PhoneNumber(country_code="+1", number="5551234567")`.
Email OTP: `authentication_type="EmailOTP"`. ID verification: `authentication_type="IdVerification"`.

## 4. Templates (TemplateRole)

```python
# DocuSign
from docusign_esign import TemplateRole

role = TemplateRole(
    email="john@example.com", name="John Doe", role_name="Employee",
    client_user_id="1001",                  # only for embedded signing
    tabs=Tabs(text_tabs=[Text(tab_label="salary", value="90000")]),
)
envelope_definition = EnvelopeDefinition(template_id="DS_TEMPLATE_ID", template_roles=[role], status="sent")
envelopes_api.create_envelope(account_id, envelope_definition=envelope_definition)
```

```python
# BoldSign
from functools import lru_cache

@lru_cache(maxsize=256)
def role_index_for(template_id: str, role_name: str) -> int:
    """Map a DocuSign role_name to the BoldSign role index once."""
    props = template_api.get_properties(template_id)
    for r in props.roles or []:
        if (r.name or "").lower() == role_name.lower():
            return r.index
    raise ValueError(f'Role "{role_name}" not found in template {template_id}')

role = boldsign.Role(
    role_index=role_index_for("BS_TEMPLATE_ID", "Employee"),
    signer_name="John Doe",
    signer_email="john@example.com",
    signer_type="Signer",
    existing_form_fields=[                   # TemplateRole.tabs prefill
        boldsign.ExistingFormField(id="salary", value="90000"),
    ],
)

form = boldsign.SendForSignFromTemplateForm(
    title="Offer letter",
    roles=[role],
    cc=[boldsign.DocumentCC(email_address="manager@example.com")],   # DocuSign CarbonCopy
)
created = template_api.send_using_template("BS_TEMPLATE_ID", form)
print(created.document_id)
```

`client_user_id` has no equivalent: after the send, call `get_embedded_sign_link` for that signer (section 5).
Composite templates: see `examples/send_document_using_multiple_template.py` in the SDK repo.

## 5. Embedded signing (RecipientViewRequest)

```python
# DocuSign
from docusign_esign import RecipientViewRequest

view_request = RecipientViewRequest(
    return_url="https://yourapp.com/signed", authentication_method="none",
    email="john@example.com", user_name="John Doe", client_user_id="1001",
)
view = envelopes_api.create_recipient_view(account_id, envelope_id, recipient_view_request=view_request)
return redirect(view.url)   # valid ~5 minutes, single use
```

```python
# BoldSign
from datetime import datetime, timedelta, timezone

link = document_api.get_embedded_sign_link(
    document_id=document_id,
    signer_email="john@example.com",          # replaces email + user_name + client_user_id
    sign_link_valid_till=datetime.now(timezone.utc) + timedelta(minutes=30),
    redirect_url="https://yourapp.com/signed", # return_url
)
return redirect(link.sign_link)
```

Field map: `return_url` to `redirect_url`; `email`, `user_name`, `client_user_id` to `signer_email`; `authentication_method`, `ping_url`, `frame_ancestors`, `message_origins` have no equivalent. DocuSign does not email embedded recipients; pass `disable_emails=True` on `SendForSign` if BoldSign should not email them either (applies to every recipient).

## 6. Embedded sending and drafts (create_sender_view, status "created")

```python
# DocuSign
envelope_definition.status = "created"
draft = envelopes_api.create_envelope(account_id, envelope_definition=envelope_definition)
view = envelopes_api.create_sender_view(account_id, draft.envelope_id,
                                        envelope_view_request={"return_url": "https://yourapp.com/sent"})
```

```python
# BoldSign
req = boldsign.EmbeddedDocumentRequest(
    title="Contract",
    signers=[signer],
    cc=[boldsign.DocumentCC(email_address="manager@example.com")],   # CC works on embedded sends too
    enable_signing_order=True,     # when signers have signer_order
    use_text_tags=True,            # when the file carries text tags
    files=["contract.pdf"],
    redirect_url="https://yourapp.com/sent",
    show_toolbar=True,
    show_save_button=True,     # lets the sender save a draft
    show_send_button=True,
)
resp = document_api.create_embedded_request_url_document(embedded_document_request=req)
print(resp.send_url, resp.document_id)

# Later, send a saved draft without the UI:
document_api.draft_send(document_id=resp.document_id)
```

### Draft from a template (envelope with `template_id` and status `"created"`)

When the DocuSign draft was built from a template (`template_id` + `template_roles`), use the template version of the call. It creates a **Draft** document from the BoldSign template and returns the sender URL. Do not call `send_using_template`.

```python
# BoldSign: draft from a template
role = boldsign.Role(
    role_index=role_index_for("BS_TEMPLATE_ID", "Employee"),   # see section 4
    signer_name="John Doe",
    signer_email="john@example.com",
)
req = boldsign.EmbeddedSendTemplateFormRequest(
    title="Contract",
    roles=[role],
    cc=[boldsign.DocumentCC(email_address="manager@example.com")],
    redirect_url="https://yourapp.com/sent",
    show_toolbar=True,
    show_save_button=True,     # lets the sender save a draft
    show_send_button=True,
)
resp = template_api.create_embedded_request_url_template(
    template_id="BS_TEMPLATE_ID", embedded_send_template_form_request=req)
print(resp.send_url, resp.document_id)

# Later, send the saved draft without the UI:
document_api.draft_send(document_id=resp.document_id)
```

## 7. Status, download, list

```python
# DocuSign
env = envelopes_api.get_envelope(account_id, envelope_id)
pdf = envelopes_api.get_document(account_id, "combined", envelope_id)
cert = envelopes_api.get_document(account_id, "certificate", envelope_id)
changes = envelopes_api.list_status_changes(account_id, from_date="2026-01-01", status="completed")
```

```python
# BoldSign
props = document_api.get_properties(document_id=document_id)        # props.status
pdf = document_api.download_document(document_id=document_id)       # signed PDF bytes
audit = document_api.download_audit_log(document_id=document_id)    # audit trail (certificate)
docs = document_api.list_documents(page=1, page_size=50, status=["Completed"])
```

## 8. Remind, void, delete

```python
# DocuSign
envelopes_api.update(account_id, envelope_id, resend_envelope="true")
envelopes_api.update(account_id, envelope_id, envelope=Envelope(status="voided", voided_reason="Cancelled"))
```

```python
# BoldSign
document_api.remind_document(
    document_id=document_id,
    receiver_emails=["john@example.com"],
    reminder_message=boldsign.ReminderMessage(message="Please sign the document"),
)
document_api.revoke_document(document_id=document_id,
                             revoke_document=boldsign.RevokeDocument(message="Cancelled"))  # voided -> Revoked
document_api.delete_document(document_id=document_id)   # delete_permanently=True to purge
```

## 9. Send on behalf of another user

Replace per-user JWT impersonation with sender identities (`boldsign.SenderIdentitiesApi`): create the identity, the user approves by email (`SenderIdentityVerified` webhook), then pass `on_behalf_of="user@client.com"` on `SendForSign`. See `examples/send_document_on_behalf.py`.

## 10. Configuration

```bash
# Remove
DOCUSIGN_INTEGRATION_KEY  DOCUSIGN_USER_ID  DOCUSIGN_ACCOUNT_ID  DOCUSIGN_PRIVATE_KEY  DOCUSIGN_BASE_PATH
# Add
BOLDSIGN_API_KEY
BOLDSIGN_WEBHOOK_SECRET
BOLDSIGN_BASE_URL=https://api.boldsign.com
```

Webhooks: see `webhooks.md`.
