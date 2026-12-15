import com.boldsign.ApiClient;
import com.boldsign.ApiException;
import com.boldsign.Configuration;
import com.boldsign.api.DocumentApi;
import com.boldsign.model.DocumentCreated;
import com.boldsign.model.DocumentSigner;
import com.boldsign.model.FormField;
import com.boldsign.model.Rectangle;
import com.boldsign.model.SendForSign;

import java.io.File;
import java.util.Arrays;

public class Snippet {
    public static void main(String[] args) {
        ApiClient client = Configuration.getDefaultApiClient();
        client.setApiKey(System.getenv("BOLDSIGN_API_KEY"));
        DocumentApi documentApi = new DocumentApi(client);

        // Signature field the in-person signer will fill out
        FormField signatureField = new FormField();
        signatureField.setFieldType(FormField.FieldTypeEnum.SIGNATURE);
        signatureField.setPageNumber(1);
        signatureField.setBounds(new Rectangle().x(100f).y(100f).width(200f).height(50f));

        // DocuSign InPersonSigner -> BoldSign DocumentSigner with signerType IN_PERSON_SIGNER
        DocumentSigner inPersonSigner = new DocumentSigner();
        inPersonSigner.setName("Jane Customer");                         // the person signing in person
        inPersonSigner.setEmailAddress("jane.customer@example.com");
        inPersonSigner.setSignerType(DocumentSigner.SignerTypeEnum.IN_PERSON_SIGNER);
        inPersonSigner.setHostEmail("host.agent@yourcompany.com");       // the host who hosts the signing session
        inPersonSigner.setFormFields(Arrays.asList(signatureField));

        SendForSign sendForSign = new SendForSign();
        sendForSign.setTitle("Agreement - signed in person");
        sendForSign.setFiles(Arrays.asList(new File("agreement.pdf")));
        sendForSign.setSigners(Arrays.asList(inPersonSigner));

        try {
            DocumentCreated created = documentApi.sendDocument(sendForSign);
            System.out.println("Document ID: " + created.getDocumentId());
        } catch (ApiException e) {
            System.err.println("BoldSign API error: " + e.getCode() + " " + e.getResponseBody());
        }
    }
}
