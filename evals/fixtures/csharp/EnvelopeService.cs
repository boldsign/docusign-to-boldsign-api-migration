using DocuSign.eSign.Api;
using DocuSign.eSign.Client;
using DocuSign.eSign.Model;

public class EnvelopeService {
    public string Send(string accountId, string token) {
        var apiClient = new ApiClient("https://demo.docusign.net/restapi");
        var envelopesApi = new EnvelopesApi(apiClient);
        var signer = new Signer { Email = "a@b.com", Name = "A", RecipientId = "1", RoutingOrder = "1", ClientUserId = "1001" };
        signer.Tabs = new Tabs { SignHereTabs = new List<SignHere> { new SignHere { AnchorString = "/sn1/", XPosition = "10" } } };
        var host = new InPersonSigner { HostEmail = "h@b.com", SignerName = "Walk in" };
        var env = new EnvelopeDefinition { EmailSubject = "Sign", Status = "sent" };
        var summary = envelopesApi.CreateEnvelope(accountId, env);
        var view = envelopesApi.CreateRecipientView(accountId, summary.EnvelopeId, new RecipientViewRequest { ReturnUrl = "https://x", FrameAncestors = new List<string>() });
        return view.Url;
    }
}
