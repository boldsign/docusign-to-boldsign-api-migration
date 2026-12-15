I converted `evals/fixtures/python/sign.py` to the BoldSign Python SDK. The new version is in `sign.py`, and `requirements.txt` now lists `boldsign` in place of `docusign-esign`. I checked that it compiles, but I haven't run it against BoldSign.

**Before you ship it:** the original function never attached its signer or CC to the envelope, and it included no document. The new version fixes both, so it does something the old one didn't. The file path is a placeholder you need to fill in (marked in the code).

## What changed

| DocuSign (before) | BoldSign (after) |
| --- | --- |
| `from docusign_esign import ...`, `ApiClient().host = demo.docusign.net` | `import boldsign`, `boldsign.Configuration(api_key=$BOLDSIGN_API_KEY, host=$BOLDSIGN_BASE_URL)` |
| `send(account_id, token)` | `send(files=("contract.pdf",), return_url="https://x")`. `account_id` and `token` are removed because the API key sets the account. **Update your callers.** |
| `Signer(..., routing_order="1", client_user_id="1001")` | `DocumentSigner(signer_type="Signer", signer_order=1)`. `client_user_id` is removed. |
| `SignHere(anchor_string="/sn1/")` | `use_text_tags=True` on the send. The anchor text in the PDF must become a BoldSign text tag (see TODO). |
| `formula_tabs=[]` | Dropped, since it was empty. |
| `CarbonCopy(email, name, recipient_id)` | `DocumentCC(email_address="c@b.com")`. BoldSign CCs are email only, so the name is dropped. |
| `EnvelopeDefinition(email_subject="Sign", composite_templates=[CompositeTemplate()], status="sent")` | `SendForSign(title="Sign", signers=[...], cc=[...], files=[...])` |
| `create_envelope(account_id, ...)` | `document_api.send_document(send_for_sign)` returns `document_id` |
| `create_recipient_view(..., RecipientViewRequest(return_url=...))` | `get_embedded_sign_link(document_id, signer_email, sign_link_valid_till, redirect_url)` returns `sign_link` |
| `get_document(account_id, "combined", envelope_id)` | `download_document(document_id=...)` |

The function now returns `(document_id, sign_link, pdf)`. The original computed these values and then threw them away.

Config: remove the DocuSign settings and add `BOLDSIGN_API_KEY` and, optionally, `BOLDSIGN_BASE_URL` (`https://api.boldsign.com` or `https://eu-api.boldsign.com`). Don't hardcode the key.

## Decisions for you (marked `TODO(boldsign-migration):` in the code)

1. **Signature placement.** I didn't make up text-tag syntax. Replace the `/sn1/` text in your PDF with a BoldSign signature text tag (https://developers.boldsign.com/documents/text-tags/). Or remove `use_text_tags` and give the signer a `FormField(field_type="Signature", page_number=..., bounds=Rectangle(x, y, width, height))`. Width and height are required.
2. **Composite template.** The empty `CompositeTemplate()` had no template ID or documents, so I replaced it with a plain file send. If you actually combine templates, you need BoldSign's "send using multiple templates" / merge-and-send flow instead.
3. **Emails.** DocuSign doesn't email embedded (`client_user_id`) signers. BoldSign emails everyone unless `disable_emails=True` is set, and that flag applies to every recipient, including the CC. I set `DISABLE_EMAILS = True` to keep the embedded signer from getting email. That also means **the CC gets no email**. If the CC must be notified, set it to `False`, and the signer will then get an email too.
4. **Attached recipients.** As noted at the top, the original never put `signer` or `cc` on the envelope. I assumed that was a bug and attached them.

## Behaviour differences

- **Send is asynchronous.** `send_document` returns a `document_id` before processing finishes. Calling `get_embedded_sign_link` and `download_document` right after the send can fail while the document is still processing. In production, handle the `Sent` / `SendFailed` webhooks, generate the sign link when the user opens the signing page, and download after `Completed`. Use webhooks rather than polling, because BoldSign has rate limits.
- **Link lifetime.** A DocuSign recipient view URL works once and lasts about 5 minutes. A BoldSign sign link lasts until `sign_link_valid_till`, which I set to 30 minutes. Still generate it on demand.
- **Signing order.** With one signer, `enable_signing_order` isn't needed. If you add more ordered signers, set `enable_signing_order=True`, or BoldSign will send to them all at once.
- **No direct equivalent:** `recipient_id` (not needed), and the CC's display name.

## Test checklist (BoldSign sandbox first: https://account.boldsign.com/signup?planId=1076)

- [ ] `pip install -r requirements.txt`, with `BOLDSIGN_API_KEY` set to a sandbox key.
- [ ] Send a real PDF that contains the BoldSign signature text tag, and confirm the signature field shows up for `a@b.com`.
- [ ] Confirm the `Sent` webhook arrives (and test `SendFailed` with a bad file).
- [ ] Open `sign_link`, sign, and check the redirect to `return_url`.
- [ ] Check who gets email for your chosen `DISABLE_EMAILS` setting (signer and CC).
- [ ] Confirm the CC gets the completed copy if you need that.
- [ ] Check that `download_document` returns the PDF, both before and after completion.
- [ ] Update every caller of `send(account_id, token)` to the new signature.
