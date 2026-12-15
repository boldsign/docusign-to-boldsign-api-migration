"""Embedded signing with BoldSign (migrated from DocuSign eSignature).

pip install boldsign
"""
import boldsign

BOLDSIGN_HOST = "https://api.boldsign.com"  # EU accounts: https://api-eu.boldsign.com


def send(api_key, file_path, return_url="https://x"):
    """Send a document for embedded signing, get the signer's signing URL and
    download the combined PDF.

    Returns (document_id, sign_link, pdf_bytes).
    """
    configuration = boldsign.Configuration(api_key=api_key, host=BOLDSIGN_HOST)
    # For OAuth instead of an API key: boldsign.Configuration(access_token=token, host=BOLDSIGN_HOST)

    with boldsign.ApiClient(configuration) as api_client:
        document_api = boldsign.DocumentApi(api_client)

        # DocuSign Signer (recipient_id=1, routing_order=1, client_user_id=1001)
        # -> BoldSign DocumentSigner. BoldSign has no client_user_id: any signer can
        # be signed in-app via get_embedded_sign_link. Signature field placement
        # comes from the text tag {{@sn1}} defined below (replaces anchor "/sn1/").
        signer = boldsign.DocumentSigner(
            name="A",
            emailAddress="a@b.com",
            signerType="Signer",
            signerOrder=1,
        )

        # DocuSign CarbonCopy -> BoldSign DocumentCC
        cc = boldsign.DocumentCC(emailAddress="c@b.com")

        # DocuSign anchor tab SignHere(anchor_string="/sn1/") -> BoldSign text tag.
        # The PDF must contain the placeholder {{@sn1}} where the signature goes.
        sign_here = boldsign.TextTagDefinition(
            definitionTag="sn1",
            type="Signature",
            signerIndex=1,
            isRequired=True,
            size=boldsign.Size(width=150, height=40),
        )

        send_for_sign = boldsign.SendForSign(
            title="Sign",                 # DocuSign email_subject
            files=[file_path],            # DocuSign composite template document
            signers=[signer],
            cc=[cc],
            enableSigningOrder=True,      # DocuSign routing_order
            useTextTags=True,
            textTagDefinitions=[sign_here],
            disableEmails=True,           # embedded flow: don't email the signer (remove to keep emails)
        )

        # DocuSign create_envelope(status="sent") -> send_document (sends immediately)
        created = document_api.send_document(send_for_sign=send_for_sign)
        document_id = created.document_id

        # DocuSign create_recipient_view -> get_embedded_sign_link
        sign_link = document_api.get_embedded_sign_link(
            document_id=document_id,
            signer_email="a@b.com",
            redirect_url=return_url,
        ).sign_link

        # DocuSign get_document(..., "combined", ...) -> download_document
        # (returns the full PDF; call after signing completes for the signed copy,
        # ideally triggered by a "Completed" webhook event)
        pdf = document_api.download_document(document_id=document_id)

        return document_id, sign_link, pdf
