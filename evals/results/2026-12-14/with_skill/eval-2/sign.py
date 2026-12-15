import os
from datetime import datetime, timedelta, timezone

import boldsign

# Embedded signers are not emailed by DocuSign (client_user_id). BoldSign emails every
# recipient unless disable_emails is set, and the flag applies to ALL recipients,
# including the CC below.
# TODO(boldsign-migration): decide whether the CC recipient must still be emailed.
# If so, set this to False (the embedded signer will then also get an email).
DISABLE_EMAILS = True


def _configuration():
    return boldsign.Configuration(
        api_key=os.environ["BOLDSIGN_API_KEY"],
        host=os.getenv("BOLDSIGN_BASE_URL", "https://api.boldsign.com"),  # EU: https://eu-api.boldsign.com
    )


def send(files=("contract.pdf",), return_url="https://x"):
    # account_id and token are gone: BoldSign takes the account from the API key.
    # TODO(boldsign-migration): the DocuSign version attached no document (only an empty
    # CompositeTemplate). Pass the real file path(s) here, or use file_urls=[...] instead.
    with boldsign.ApiClient(_configuration()) as api_client:
        document_api = boldsign.DocumentApi(api_client)

        # Signer: client_user_id removed; the embedded link is requested by email below.
        # Anchor "/sn1/" -> BoldSign text tag. TODO(boldsign-migration): replace the "/sn1/"
        # anchor text in the PDF with a BoldSign signature text tag for this signer
        # (syntax: https://developers.boldsign.com/documents/text-tags/), or drop
        # use_text_tags and give the signer a form_fields list with
        # boldsign.FormField(field_type="Signature", page_number=1,
        #                    bounds=boldsign.Rectangle(x=..., y=..., width=200, height=50)).
        # formula_tabs was an empty list in the DocuSign code, so nothing to migrate.
        signer = boldsign.DocumentSigner(
            name="A",
            email_address="a@b.com",
            signer_type="Signer",
            signer_order=1,  # routing_order="1"; only one signer, so enable_signing_order is not needed
        )
        cc = boldsign.DocumentCC(email_address="c@b.com")  # BoldSign CC is email only (name "C" dropped)

        # TODO(boldsign-migration): composite_templates=[CompositeTemplate()] had no template
        # or documents, so it is replaced by a plain file send. If you really combine
        # templates, use "send using multiple templates" / merge and send instead.
        send_for_sign = boldsign.SendForSign(
            title="Sign",  # email_subject
            signers=[signer],
            cc=[cc],
            files=list(files),
            use_text_tags=True,
            disable_emails=DISABLE_EMAILS,
        )
        created = document_api.send_document(send_for_sign)
        document_id = created.document_id
        # Send is asynchronous: confirm with the Sent / SendFailed webhook. The two calls
        # below can fail if the document is still processing; in production, request the
        # sign link and download on demand (e.g. after the Sent webhook), not inline.

        link = document_api.get_embedded_sign_link(
            document_id=document_id,
            signer_email="a@b.com",  # replaces email + user_name + client_user_id
            sign_link_valid_till=datetime.now(timezone.utc) + timedelta(minutes=30),
            redirect_url=return_url,  # return_url
        )

        # get_document(..., "combined", ...) -> download_document (PDF bytes)
        pdf = document_api.download_document(document_id=document_id)

        return document_id, link.sign_link, pdf
