# EnvelopeService.cs migrated to BoldSign

I ran the DocuSign scanner on `evals/fixtures/csharp`. It found 23 usages: 12 map directly and 11 need a change. None need manual redesign. It also flagged `App.csproj`. Both files are converted:

- `EnvelopeService.cs`: the full migrated file
- `App.csproj`: `DocuSign.eSign` replaced with `BoldSign.Api`. Run `dotnet add package BoldSign.Api` to pin the current version instead of `*`.

## What changed

| DocuSign | BoldSign |
| --- | --- |
| `ApiClient("https://demo.docusign.net/restapi")`, `accountId`, `token` | `new ApiClient(baseUrl, apiKey)` + `DocumentClient`. The key comes from `BOLDSIGN_API_KEY` and the base URL from `BOLDSIGN_BASE_URL` (defaults to `https://api.boldsign.com`; EU accounts use `https://eu-api.boldsign.com`). `accountId` and `token` are gone. |
| `EnvelopesApi.CreateEnvelope` | `documentClient.SendDocument(SendForSign)` |
| `EnvelopeDefinition { EmailSubject, Status = "sent" }` | `SendForSign { Title = "Sign" }`. BoldSign sends as soon as you call it, so there is no `Status`. |
| `Signer { RoutingOrder = "1", ClientUserId = "1001" }` | `DocumentSigner(..., SignerType.Signer, signerOrder: 1)`. `ClientUserId` is removed. |
| `RoutingOrder` | `signerOrder` on each signer **plus** `EnableSigningOrder = true` on the send. BoldSign ignores `signerOrder` unless this is set. |
| `SignHere { AnchorString = "/sn1/" }` | A BoldSign text tag in the PDF (e.g. `{{sign|1}}` in place of `/sn1/`) + `UseTextTags = true`. |
| `InPersonSigner { HostEmail, SignerName }` | `DocumentSigner(..., SignerType.InPersonSigner, hostEmail: "h@b.com")` |
| `CreateRecipientView(RecipientViewRequest { ReturnUrl })` | `GetEmbeddedSignLink(documentId, signerEmail, signLinkValidTill, redirectUrl)` → `.SignLink` |
| `FrameAncestors` | Removed. BoldSign has no matching setting and supports iframe embedding natively. |

The method signature changed from `Send(string accountId, string token)` to `Send(string filePath)`, because BoldSign has no account ID and a send needs a file. Update the callers.

## Problems in the original code (handled; please confirm)

1. **No document was attached.** `EnvelopeDefinition` had no `Documents`. BoldSign rejects a send with no file, so the PDF path is now a parameter.
2. **The recipients were never attached.** `signer` and `host` were built but never added to `env.Recipients`, so this DocuSign call would not have done what was intended. The migrated code adds both to `Signers`.
3. **`XPosition = "10"` with an anchor.** DocuSign ignores `XPosition` when `AnchorString` is set (anchor offsets use `AnchorXOffset`), so I did not carry it over.
4. **`RecipientViewRequest` had no `UserName`/`Email`/`ClientUserId`.** BoldSign only needs the signer email (`a@b.com`).

## Decisions you need to make

- **Anchor tabs → text tags.** Put the BoldSign tag in your source document where `/sn1/` is now. Check the exact syntax, including the required flag, label and field ID, at https://developers.boldsign.com/documents/text-tags/. If you can't edit the document, the file contains a commented-out fixed-coordinate `FormField` (`Bounds` needs a width and height) to use instead.
- **In-person signer's routing order.** The DocuSign `InPersonSigner` had no `RoutingOrder`, so DocuSign defaulted it to 1 and it signed in parallel with signer A. I set `signerOrder: 2` (after A). Change it if you need different behaviour.
- **In-person signer's email and fields.** DocuSign had no `SignerEmail` and no tabs for this signer. Replace the `TODO-walk-in-signer@example.com` placeholder, and add a `{{sign|2}}` tag if they must sign.
- **Emails.** DocuSign never emailed signer A, because A had a `ClientUserId`. BoldSign emails every signer unless `DisableEmails = true`, and that flag applies to **all** recipients, including the in-person host. I set it to `true` to keep A's behaviour. Remove it if the host must get an email.
- **Asynchronous send.** `SendDocument` returns a `DocumentId` before processing finishes, and `GetEmbeddedSignLink` straight after it can fail. In production, subscribe to the `Sent` / `SendFailed` webhooks and request the sign link when the user opens the signing page.
- **Link lifetime.** DocuSign view URLs lasted about 5 minutes and worked once. BoldSign links last until `signLinkValidTill`, which I set to 30 minutes. Still generate them on demand.

Every open item is marked `TODO(boldsign-migration):` in the code.

## Please verify against the SDK

The skill's C# reference says some C# member names have not been checked against the current `BoldSign.Api` package. Confirm these compile:
- the `hostEmail` parameter on the `DocumentSigner` constructor
- `SendForSign.UseTextTags` (the C# reference names `useTextTags` but has no C# example)

## Test checklist (BoldSign sandbox: https://account.boldsign.com/signup?planId=1076)

- [ ] `BOLDSIGN_API_KEY` is set from configuration or a secret store, never committed. Set `BOLDSIGN_BASE_URL` for EU accounts.
- [ ] A PDF with the `{{sign|1}}` tag sends, and the Signature field appears where `/sn1/` was.
- [ ] Signer A signs first, then the in-person signer, with the host `h@b.com` in your BoldSign organization.
- [ ] No signer emails are sent while `DisableEmails = true`. Check this is acceptable for the host.
- [ ] The `Sent` webhook arrives, and a forced bad send raises `SendFailed`.
- [ ] `GetEmbeddedSignLink` returns a working link in your iframe, and redirects to `https://x` after signing.
- [ ] A link used after `signLinkValidTill` is refused.
- [ ] Callers of `Send(...)` are updated to the new signature.
