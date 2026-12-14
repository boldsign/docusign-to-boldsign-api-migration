import com.boldsign.ApiClient;
import com.boldsign.ApiException;
import com.boldsign.Configuration;
import com.boldsign.api.DocumentApi;
import com.boldsign.model.*;

import java.io.File;
import java.util.Arrays;

public class Snippet {

    static FormField field(FormField.FieldTypeEnum type, float x, float y, float w, float h, String id) {
        FormField f = new FormField();
        f.setFieldType(type);
        f.setPageNumber(1);                                          // Integer, not String
        f.setBounds(new Rectangle().x(x).y(y).width(w).height(h));   // width/height required
        f.setIsRequired(true);
        if (id != null) f.setId(id);                                 // DocuSign tabLabel
        return f;
    }

    public static void main(String[] args) throws ApiException {
        ApiClient apiClient = Configuration.getDefaultApiClient();
        apiClient.setApiKey(System.getenv("BOLDSIGN_API_KEY"));     // never hardcode the key
        // apiClient.setBasePath("https://eu-api.boldsign.com");    // EU accounts
        DocumentApi documentApi = new DocumentApi(apiClient);

        // Was: InPersonSigner (hostEmail, hostName, signerName, signerEmail, routingOrder)
        DocumentSigner inPerson = new DocumentSigner();
        inPerson.setName("Walk-in Customer");                        // signerName
        inPerson.setEmailAddress("customer@example.com");            // signerEmail
        inPerson.setSignerType(DocumentSigner.SignerTypeEnum.IN_PERSON_SIGNER);
        inPerson.setHostEmail("agent@yourco.com");                   // must be a user in your BoldSign organization
        // TODO(boldsign-migration): DocuSign hostName has no field here; the host is identified by hostEmail.
        inPerson.setSignerOrder(1);                                  // routingOrder
        inPerson.setFormFields(Arrays.asList(
            field(FormField.FieldTypeEnum.SIGNATURE, 100f, 500f, 200f, 50f, null)));  // was signHereTabs

        SendForSign sendForSign = new SendForSign();
        sendForSign.setTitle("Please sign this document");          // emailSubject
        sendForSign.setMessage("Please review and sign.");          // emailBlurb
        sendForSign.setSigners(Arrays.asList(inPerson));
        sendForSign.setEnableSigningOrder(true);                    // only matters with several signers
        sendForSign.setFiles(Arrays.asList(new File("contract.pdf")));

        DocumentCreated created = documentApi.sendDocument(sendForSign);
        System.out.println(created.getDocumentId());
        // Send completes asynchronously: confirm with the Sent / SendFailed webhook
    }
}
