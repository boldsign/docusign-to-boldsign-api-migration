import com.docusign.esign.api.EnvelopesApi;
import com.docusign.esign.client.ApiClient;
import com.docusign.esign.model.*;

public class Sender {
    public String send(String accountId) throws Exception {
        ApiClient apiClient = new ApiClient("https://demo.docusign.net/restapi");
        EnvelopesApi envelopesApi = new EnvelopesApi(apiClient);
        InPersonSigner ip = new InPersonSigner();
        ip.setHostEmail("h@b.com");
        ip.setRoutingOrder("1");
        TemplateRole role = new TemplateRole();
        role.setRoleName("Employee");
        EnvelopeDefinition env = new EnvelopeDefinition();
        env.setStatus("created");
        EnvelopeSummary s = envelopesApi.createEnvelope(accountId, env);
        Envelope e = envelopesApi.getEnvelope(accountId, s.getEnvelopeId());
        return e.getStatus();
    }
}
