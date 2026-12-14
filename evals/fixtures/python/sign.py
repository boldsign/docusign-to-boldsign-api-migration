from docusign_esign import ApiClient, EnvelopesApi, EnvelopeDefinition, Signer, CarbonCopy, SignHere, Tabs, Recipients, RecipientViewRequest, CompositeTemplate

def send(account_id, token):
    api_client = ApiClient()
    api_client.host = "https://demo.docusign.net/restapi"
    signer = Signer(email="a@b.com", name="A", recipient_id="1", routing_order="1", client_user_id="1001",
                    tabs=Tabs(sign_here_tabs=[SignHere(anchor_string="/sn1/")], formula_tabs=[]))
    cc = CarbonCopy(email="c@b.com", name="C", recipient_id="2")
    env = EnvelopeDefinition(email_subject="Sign", composite_templates=[CompositeTemplate()], status="sent")
    envelopes_api = EnvelopesApi(api_client)
    summary = envelopes_api.create_envelope(account_id, envelope_definition=env)
    view = envelopes_api.create_recipient_view(account_id, summary.envelope_id, recipient_view_request=RecipientViewRequest(return_url="https://x"))
    pdf = envelopes_api.get_document(account_id, "combined", summary.envelope_id)
