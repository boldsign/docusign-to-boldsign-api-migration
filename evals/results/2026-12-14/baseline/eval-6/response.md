# DocuSign → BoldSign migration: `EnvelopeService.cs`

I wrote the migrated code to `EnvelopeService.cs` and `App.csproj`. I couldn't compile it because there's no .NET SDK in this environment, and I didn't call any live APIs. I wrote it from my knowledge of the BoldSign .NET SDK (`BoldSign.Api`). Check the constructor and property names against the SDK version you install.

## Package

```diff
- <PackageReference Include="DocuSign.eSign" Version="6.8.0" />
+ <PackageReference Include="BoldSign.Api" Version="*" />
```
The csproj uses `Version="*"` as a placeholder. Pin it to the current version on NuGet.

## What maps to what

| DocuSign | BoldSign |
|---|---|
| `ApiClient(basePath)` + OAuth token + `accountId` | `ApiClient("https://api.boldsign.com", apiKey)`. No account ID is needed. Use `api-eu.boldsign.com` for the EU region. |
| `EnvelopesApi` | `DocumentClient` |
| `EnvelopeDefinition { EmailSubject, Status = "sent" }` + `CreateEnvelope` | `SendForSign { Title, Message, ... }` + `SendDocument`, which sends immediately |
| `Signer { RoutingOrder = "1" }` | `DocumentSigner { SignerOrder = 1 }` + `EnableSigningOrder = true` |
| `InPersonSigner { HostEmail, SignerName }` | `DocumentSigner(signerType: SignerType.InPersonSigner) { HostEmail }` |
| `SignHere { AnchorString = "/sn1/", XPosition = "10" }` | Text tag `{{@sn1}}` in the PDF + `TextTagDefinition("sn1", FieldType.Signature, signerIndex: 1) { Offset = (10, 0) }` with `UseTextTags = true` |
| `ClientUserId` + `CreateRecipientView(...).Url` | `GetEmbeddedSignLink(documentId, signerEmail, validTill, redirectUrl).SignLink` |
| `RecipientViewRequest.ReturnUrl` | `redirectUrl` |
| `RecipientViewRequest.FrameAncestors` | No per-call setting |

## Things you need to act on

1. **Anchor text has to change in your PDFs.** BoldSign doesn't search for any plain string the way DocuSign anchors do. It uses text tags, so replace `/sn1/` in the source document with `{{@sn1}}`. Signer 1 now signs at `{{@sn1}}`. The in-person signer gets a second tag, `{{@sn2}}` (see item 3). If you can't change the documents, the other option is fixed coordinates: `FormField` with `Bounds = new Rectangle(x, y, w, h)` and a `PageNumber`.
2. **Offset units.** DocuSign's `XPosition`/`AnchorXOffset` defaults to pixels. BoldSign offsets are in points. Check the placement once in a test send.
3. **Bugs carried over from the original code.** I fixed these, so check that the fixes match what you intended:
   - The `signer` and the `InPersonSigner` were built but **never added to the envelope**, and no document was attached. As written, `CreateEnvelope` would have failed. The migrated version attaches both recipients and takes a `pdfPath` argument.
   - I treated the in-person signer as routing step 2, signing at `{{@sn2}}`. If it was dead code, delete it, its `sn2` definition and the `SignerOrder` it uses.
4. **Embedded signing and email.** BoldSign has no `ClientUserId`. Any signer can be given an embedded link through `GetEmbeddedSignLink`, but BoldSign still emails signers by default. To get DocuSign's captive-recipient behaviour (no email), set `DisableEmails = true`.
5. **FrameAncestors.** BoldSign has no per-request iframe allow-list. If you relied on `FrameAncestors` to limit where the signing page can be embedded, enforce that with your own CSP or app logic.
6. **Timing.** `SendDocument` returns before the document has finished processing. If `GetEmbeddedSignLink` fails right after sending, add a short retry, or wait for the `Sent` webhook.
7. **Signature change.** The constructor now takes `apiKey` (and an optional base URL) in place of `accountId`/`token`, and `Send` takes `pdfPath`. Update the callers. Load the API key from configuration or a secret store, not source code.
8. **Email subject.** `EmailSubject` becomes `Title` and `Message`. BoldSign builds the email from these plus your brand's email template.

## Test checklist (sandbox or a BoldSign trial account)
- Send a PDF containing `{{@sn1}}`/`{{@sn2}}`, and check that the signature boxes appear in the right place.
- Check that signer 2 (the in-person host) gets the document only after signer 1 has signed.
- Open the embedded sign link, sign, and check that it redirects to `https://x`.
