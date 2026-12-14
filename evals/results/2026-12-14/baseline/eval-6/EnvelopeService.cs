using System;
using System.Collections.Generic;
using System.IO;
using BoldSign.Api;
using BoldSign.Model;

// Migrated from DocuSign.eSign (EnvelopesApi.CreateEnvelope + CreateRecipientView)
// to the BoldSign .NET SDK (DocumentClient.SendDocument + GetEmbeddedSignLink).
public class EnvelopeService
{
    private readonly DocumentClient documentClient;

    // DocuSign: new ApiClient("https://demo.docusign.net/restapi") + OAuth token + accountId.
    // BoldSign: one API key per account (or OAuth access token); no accountId is needed.
    // Use https://api.boldsign.com (US) or https://api-eu.boldsign.com (EU).
    public EnvelopeService(string apiKey, string baseUrl = "https://api.boldsign.com")
    {
        var apiClient = new ApiClient(baseUrl, apiKey);
        documentClient = new DocumentClient(apiClient);
    }

    /// <param name="pdfPath">The PDF to send. It must contain the text tag {{@sn1}}
    /// where the DocuSign document had the anchor string "/sn1/".</param>
    public string Send(string pdfPath)
    {
        // Signer: DocuSign Signer { RoutingOrder = "1", ClientUserId = "1001" }
        //   -> BoldSign DocumentSigner with SignerOrder = 1.
        // ClientUserId (embedded/captive recipient) has no equivalent; embedded signing in
        // BoldSign is done by requesting a sign link for the signer's email (see below).
        var signer = new DocumentSigner(
            signerName: "A",
            signerType: SignerType.Signer,
            signerEmail: "a@b.com")
        {
            SignerOrder = 1,
        };

        // In-person signer: DocuSign InPersonSigner { HostEmail, SignerName }
        //   -> BoldSign DocumentSigner with SignerType.InPersonSigner and HostEmail.
        // The original code built this recipient but never attached it to the envelope.
        // It is attached here as the 2nd routing step; remove it if it was dead code.
        // (BoldSign requires every signer to have a field; it signs at {{@sn2}}.)
        var inPersonSigner = new DocumentSigner(
            signerName: "Walk in",
            signerType: SignerType.InPersonSigner,
            signerEmail: "h@b.com")
        {
            HostEmail = "h@b.com",
            SignerOrder = 2,
        };

        // SignHere anchor tabs: DocuSign AnchorString = "/sn1/", XPosition = "10"
        //   -> BoldSign text tags. The PDF holds {{@sn1}}; the definition below says
        //      which field type / signer it becomes. Offset mirrors AnchorXOffset = 10.
        //      DocuSign anchor units default to pixels; BoldSign offsets are in points,
        //      so check placement visually once.
        var textTagDefinitions = new List<TextTagDefinition>
        {
            new TextTagDefinition(
                definitionId: "sn1",
                type: FieldType.Signature,
                signerIndex: 1)
            {
                IsRequired = true,
                Offset = new TextTagOffset(offsetX: 10, offsetY: 0),
                Size = new Size(width: 150, height: 40),
            },
            new TextTagDefinition(
                definitionId: "sn2",
                type: FieldType.Signature,
                signerIndex: 2)
            {
                IsRequired = true,
                Size = new Size(width: 150, height: 40),
            },
        };

        var sendForSign = new SendForSign
        {
            Title = "Sign",                       // EnvelopeDefinition has no title; BoldSign requires one
            Message = "Please sign this document.",
            // EmailSubject has no direct property; BoldSign builds the email from Title/Message
            // and your brand's email templates.
            Signers = new List<DocumentSigner> { signer, inPersonSigner },
            EnableSigningOrder = true,            // honours SignerOrder (DocuSign RoutingOrder)
            UseTextTags = true,
            TextTagDefinitions = textTagDefinitions,
            Files = new List<IDocumentFile>
            {
                new DocumentFileStream
                {
                    ContentType = "application/pdf",
                    FileData = File.OpenRead(pdfPath),
                    FileName = Path.GetFileName(pdfPath),
                },
            },
            // DocuSign captive recipients (ClientUserId) get no email. To match that, uncomment:
            // DisableEmails = true,
        };

        // DocuSign: Status = "sent" + CreateEnvelope. BoldSign: SendDocument sends immediately.
        // (For a draft, use CreateEmbeddedRequestUrl instead.)
        DocumentCreated created = documentClient.SendDocument(sendForSign);

        // DocuSign: CreateRecipientView(accountId, envelopeId, RecipientViewRequest { ReturnUrl })
        //   -> BoldSign: GetEmbeddedSignLink(documentId, signerEmail, validTill, redirectUrl).
        // FrameAncestors has no per-call equivalent: BoldSign's signing page can be iframed
        // from any origin. Restrict it with your own CSP frame-ancestors if needed.
        // Note: the document may take a few seconds to finish processing after SendDocument;
        // if this call fails immediately after sending, retry briefly or wait for the
        // "Sent" webhook event.
        EmbeddedSigningLink signLink = documentClient.GetEmbeddedSignLink(
            documentId: created.DocumentId,
            signerEmail: "a@b.com",
            signLinkValidTill: DateTime.UtcNow.AddMinutes(30),
            redirectUrl: "https://x");

        return signLink.SignLink;
    }
}
