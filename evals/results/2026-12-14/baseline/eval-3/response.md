## Short answer

BoldSign has no separate `InPersonSigner` class. An in-person signer is an ordinary **`DocumentSigner`** that has:

- `signerType` set to **`DocumentSigner.SignerTypeEnum.IN_PERSON_SIGNER`** (`"InPersonSigner"` in the REST API)
- `hostEmail` set to the person who **hosts** the signing session (DocuSign's `hostEmail`/`hostName`)

| DocuSign (`InPersonSigner`) | BoldSign Java SDK (`DocumentSigner`) |
|---|---|
| `new InPersonSigner()` | `new DocumentSigner()` + `setSignerType(SignerTypeEnum.IN_PERSON_SIGNER)` |
| `setSignerName(...)` | `setName(...)` |
| `setSignerEmail(...)` (optional) | `setEmailAddress(...)` |
| `setHostEmail(...)` / `setHostName(...)` | `setHostEmail(...)` (no host-name field; BoldSign looks the host up by email) |
| `setRoutingOrder("1")` | `setSignerOrder(1)` (only applies when `enableSigningOrder` is true) |
| `setTabs(tabs)` | `setFormFields(List<FormField>)` |
| `envelopeDefinition.getRecipients().setInPersonSigners(...)` | `sendForSign.setSigners(...)`, mixed in with your other signers |

## Example

```java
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
```

## Things to know

- **The host must be in your BoldSign organization.** `hostEmail` has to belong to a user in your account (the sender or a teammate), not an outside address. If it isn't, the API returns a validation error.
- **How the host gets in.** The host is notified, opens the document from their BoldSign account, and hands the device to the signer. To embed the hosted session in your own app, generate an embedded signing link for that signer, the way you would use DocuSign's recipient view with a host.
- **Signer email.** BoldSign still asks for a signer name and email. Use the signer's real address if you want them to get the completed copy.
- **Mixing signer types.** In-person signers can go in the same `signers` list as regular `SIGNER` and `REVIEWER` entries. To control the order, set `sendForSign.setEnableSigningOrder(true)` and `setSignerOrder(n)` on each signer.
- **Templates.** If you send from a template, set the role's signer type to in-person signer in the template, or set `signerType`/`hostEmail` on the role in the send-from-template request.

I wrote this from memory of the BoldSign Java SDK (`com.boldsign` packages). Check the exact enum constant and setter names against the SDK version you have installed before you ship.
