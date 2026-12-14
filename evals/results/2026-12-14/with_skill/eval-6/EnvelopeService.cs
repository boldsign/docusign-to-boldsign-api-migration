using System;
using System.Collections.Generic;
using System.IO;
using BoldSign.Api;
using BoldSign.Model;

public class EnvelopeService {
    // DocuSign needed accountId + an OAuth token on every call. BoldSign takes the account
    // from the API key, so both parameters are gone. The key is read from configuration,
    // never hardcoded.
    //
    // filePath: the PDF to send. The original DocuSign code never attached a Document;
    // BoldSign rejects a send with no file, so the caller now supplies one. The file must
    // contain the BoldSign text tag that replaces the DocuSign anchor "/sn1/" (see below).
    public string Send(string filePath) {
        var apiKey = Environment.GetEnvironmentVariable("BOLDSIGN_API_KEY")
            ?? throw new InvalidOperationException("BOLDSIGN_API_KEY is not set.");
        var baseUrl = Environment.GetEnvironmentVariable("BOLDSIGN_BASE_URL")
            ?? "https://api.boldsign.com"; // EU accounts: https://eu-api.boldsign.com

        var apiClient = new ApiClient(baseUrl, apiKey);
        var documentClient = new DocumentClient(apiClient);

        // DocuSign SignHere tab with AnchorString = "/sn1/" -> BoldSign text tag.
        // Replace "/sn1/" in the source document with a BoldSign signature text tag for
        // signer 1, for example:  {{sign|1}}
        // Syntax ({{field type|signer index|required|label|field id}}):
        // https://developers.boldsign.com/documents/text-tags/
        // BoldSign converts the tag to a Signature field when UseTextTags = true (set below),
        // so no FormField is declared on the signer here.
        //
        // Note: DocuSign ignores XPosition = "10" when AnchorString is set (offsets use
        // AnchorXOffset), so it has no BoldSign counterpart.
        //
        // TODO(boldsign-migration): if you cannot edit the document, drop UseTextTags and use
        // fixed coordinates instead (width and height are required):
        //   formFields: new List<FormField> {
        //       new FormField {
        //           FieldType = FieldType.Signature,
        //           PageNumber = 1,
        //           Bounds = new Rectangle(x: 10, y: 0, width: 200, height: 50),
        //           IsRequired = true
        //       }
        //   }

        // DocuSign Signer (RoutingOrder "1", ClientUserId "1001") -> DocumentSigner.
        // ClientUserId is removed: BoldSign needs no embedded marker; the signing URL is
        // requested with GetEmbeddedSignLink after the send.
        var signer = new DocumentSigner(
            name: "A",
            emailAddress: "a@b.com",
            signerType: SignerType.Signer,
            signerOrder: 1
        );

        // DocuSign InPersonSigner -> DocumentSigner with SignerType.InPersonSigner + hostEmail.
        // The host (h@b.com) must be a user in your BoldSign organization.
        // TODO(boldsign-migration): the DocuSign InPersonSigner had no SignerEmail; supply the
        // walk-in signer's email address here.
        // TODO(boldsign-migration): the DocuSign InPersonSigner had no RoutingOrder (DocuSign
        // defaults it to 1, i.e. in parallel with signer A). BoldSign signing order is opt-in and
        // set per signer; 2 here means "after signer A". Confirm the order you want.
        // TODO(boldsign-migration): the DocuSign InPersonSigner had no SignHere tab; add a text
        // tag for signer 2 (e.g. {{sign|2}}) to the document if this signer must sign.
        var inPersonSigner = new DocumentSigner(
            name: "Walk in",
            emailAddress: "TODO-walk-in-signer@example.com",
            signerType: SignerType.InPersonSigner,
            signerOrder: 2,
            hostEmail: "h@b.com"
        );

        using var fileStream = File.OpenRead(filePath);
        var documentFile = new DocumentFileStream {
            ContentType = "application/pdf",
            FileData = fileStream,
            FileName = Path.GetFileName(filePath)
        };

        // DocuSign EnvelopeDefinition (Status = "sent") -> SendForSign. BoldSign sends on the
        // API call; there is no Status property.
        // Note: the original code built the signer and in-person signer but never added them to
        // the envelope's Recipients; they are attached here, which is what the code intended.
        var sendRequest = new SendForSign {
            Title = "Sign",                       // DocuSign EmailSubject
            Signers = new List<DocumentSigner> { signer, inPersonSigner },
            Files = new List<IDocumentFile> { documentFile },
            UseTextTags = true,                   // DocuSign AnchorString -> text tags in the file
            EnableSigningOrder = true,            // DocuSign RoutingOrder; ignored by BoldSign unless enabled
            // DocuSign never emails a recipient that has ClientUserId. BoldSign emails every signer
            // unless DisableEmails is set, and the flag applies to ALL recipients (including the
            // in-person host).
            // TODO(boldsign-migration): confirm the host should also receive no email; if the host
            // needs the email, remove this line and accept that signer A is emailed too.
            DisableEmails = true
        };

        // DocuSign CreateEnvelope -> SendDocument. BoldSign send is ASYNCHRONOUS: a DocumentId
        // comes back before processing finishes. Listen for the Sent / SendFailed webhooks.
        var result = documentClient.SendDocument(sendRequest);
        var documentId = result.DocumentId;

        // DocuSign CreateRecipientView(RecipientViewRequest) -> GetEmbeddedSignLink.
        // ReturnUrl -> redirectUrl. FrameAncestors has no equivalent (iframe embedding is
        // supported natively) and is removed.
        // DocuSign view URLs lasted ~5 minutes and worked once; BoldSign links last until
        // signLinkValidTill. Keep the lifetime short and generate links on demand.
        // TODO(boldsign-migration): because the send is asynchronous, this call can fail while
        // the document is still processing. In production, request the link when the user opens
        // the signing page (after the Sent webhook), or retry here.
        var signLink = documentClient.GetEmbeddedSignLink(
            documentId: documentId,
            signerEmail: "a@b.com",
            signLinkValidTill: DateTime.UtcNow.AddMinutes(30),
            redirectUrl: "https://x"
        );

        return signLink.SignLink;
    }
}
