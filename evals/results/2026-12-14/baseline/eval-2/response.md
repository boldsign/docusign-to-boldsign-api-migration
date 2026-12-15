Here's `evals/fixtures/python/sign.py` converted from the DocuSign eSignature SDK to the BoldSign Python SDK (`pip install boldsign`). I wrote it from memory of the SDK and haven't run it against the API, so pin a `boldsign` version and test it in a sandbox account before you rely on it.

## Migrated `sign.py`

```python
import boldsign

BOLDSIGN_HOST = "https://api.boldsign.com"  # EU accounts: https://api-eu.boldsign.com


def send(api_key, file_path, return_url="https://x"):
    configuration = boldsign.Configuration(api_key=api_key, host=BOLDSIGN_HOST)
    # OAuth instead: boldsign.Configuration(access_token=token, host=BOLDSIGN_HOST)

    with boldsign.ApiClient(configuration) as api_client:
        document_api = boldsign.DocumentApi(api_client)

        signer = boldsign.DocumentSigner(
            name="A", emailAddress="a@b.com", signerType="Signer", signerOrder=1,
        )
        cc = boldsign.DocumentCC(emailAddress="c@b.com")

        # Replaces SignHere(anchor_string="/sn1/"); the PDF must contain {{@sn1}}
        sign_here = boldsign.TextTagDefinition(
            definitionTag="sn1", type="Signature", signerIndex=1, isRequired=True,
            size=boldsign.Size(width=150, height=40),
        )

        send_for_sign = boldsign.SendForSign(
            title="Sign",
            files=[file_path],
            signers=[signer],
            cc=[cc],
            enableSigningOrder=True,
            useTextTags=True,
            textTagDefinitions=[sign_here],
            disableEmails=True,
        )

        created = document_api.send_document(send_for_sign=send_for_sign)
        document_id = created.document_id

        sign_link = document_api.get_embedded_sign_link(
            document_id=document_id, signer_email="a@b.com", redirect_url=return_url,
        ).sign_link

        pdf = document_api.download_document(document_id=document_id)
        return document_id, sign_link, pdf
```

In `requirements.txt`, replace `docusign-esign==3.25.0` with `boldsign` (keep `flask==3.0.0`).

## How each DocuSign call maps to BoldSign

| DocuSign | BoldSign |
|---|---|
| `ApiClient()` with `host=demo.docusign.net` plus `account_id` and OAuth token | `Configuration(api_key=...)` or `access_token=...` with host `api.boldsign.com` (or `api-eu`). There's no account ID, and testing happens in a sandbox account on the same host. |
| `EnvelopeDefinition(email_subject, status="sent")` and `create_envelope` | `SendForSign(title=...)` and `DocumentApi.send_document`, which sends right away |
| `Signer(recipient_id, routing_order)` | `DocumentSigner(signerType="Signer", signerOrder=1)` plus `enableSigningOrder=True` |
| `client_user_id="1001"` (captive/embedded signer) | Not needed. Any signer can get an embedded link. `disableEmails=True` stops the email notification. |
| `CarbonCopy` | `DocumentCC(emailAddress=...)` in `cc=[...]` |
| `SignHere(anchor_string="/sn1/")` | A text tag: `TextTagDefinition(definitionTag="sn1", type="Signature")` with `useTextTags=True` |
| `formula_tabs=[]` | Dropped because it was empty |
| `create_recipient_view(RecipientViewRequest(return_url))` | `get_embedded_sign_link(document_id, signer_email, redirect_url).sign_link` |
| `get_document(account_id, "combined", envelope_id)` | `download_document(document_id)`, which returns the full PDF |

## Things to check

1. **Your current code sends no document.** `composite_templates=[CompositeTemplate()]` is empty, so the original never attached a file or a server template. BoldSign needs a file, so `send()` now takes `file_path`. If you were using a DocuSign server template, recreate it in BoldSign and use `TemplateApi.send_template(template_id=..., send_for_sign_from_template=...)` instead.
2. **The anchor placeholder in the PDF has to change.** BoldSign looks for text tags, not plain anchor strings, so the placeholder in your PDFs must change from `/sn1/` to `{{@sn1}}`. If you can't edit the PDFs, place the field by coordinates instead: `FormField(fieldType="Signature", pageNumber=1, bounds=Rectangle(x=..., y=..., width=..., height=...))` passed in `DocumentSigner(formFields=[...])`.
3. **The function signature changed.** It was `send(account_id, token)` and is now `send(api_key, file_path, return_url)`. It also returns `(document_id, sign_link, pdf)`, where the original returned nothing. Update the callers, and probably your Flask route.
4. **Download the PDF after signing.** Like the original, the code downloads the PDF straight after sending, before anyone has signed. To get the signed copy, call `download_document` after BoldSign's `Completed` webhook fires.
5. **Embedded link expiry.** The link expires. Pass `sign_link_valid_till` if you need to control how long it lasts, and generate a fresh link for each signing session.
6. **Check the field names against your SDK version.** I used the camelCase field aliases (`emailAddress`, `signerType`, and so on), which the pydantic models accept. Confirm them against the `boldsign` version you install.
