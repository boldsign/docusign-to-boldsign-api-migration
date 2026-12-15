In BoldSign there is no separate `InPersonSigner` class. You use a regular **`DocumentSigner`**, set its signer type to **`DocumentSigner.SignerTypeEnum.IN_PERSON_SIGNER`**, and pass the host with **`setHostEmail(...)`**.

### Field mapping

| DocuSign `InPersonSigner` | BoldSign `DocumentSigner` |
| --- | --- |
| `new InPersonSigner()` | `new DocumentSigner()` + `setSignerType(DocumentSigner.SignerTypeEnum.IN_PERSON_SIGNER)` |
| `setSignerName(...)` | `setName(...)` |
| `setSignerEmail(...)` | `setEmailAddress(...)` |
| `setHostEmail(...)` | `setHostEmail(...)`. The host **must be a user in your BoldSign organization** |
| `setHostName(...)` | No matching field. The host is identified by `hostEmail` alone |
| `setRoutingOrder("2")` | `setSignerOrder(2)` (an Integer). Also call `sendForSign.setEnableSigningOrder(true)` |
| `setRecipientId(...)` | Not needed |
| `setTabs(...)` (`signHereTabs`, ...) | `setFormFields(...)` with `FormField` objects (`FieldTypeEnum.SIGNATURE`, ...) |
| `recipients.setInPersonSigners(list)` | Add it to `sendForSign.setSigners(list)` with your other signers |

### Before (DocuSign)

```java
InPersonSigner inPerson = new InPersonSigner();
inPerson.setHostEmail("agent@yourco.com"); inPerson.setHostName("Agent");
inPerson.setSignerName("Walk-in Customer"); inPerson.setSignerEmail("customer@example.com");
inPerson.setRecipientId("3"); inPerson.setRoutingOrder("2");
recipients.setInPersonSigners(Arrays.asList(inPerson));
```

### After (BoldSign)

```java
DocumentSigner inPerson = new DocumentSigner();
inPerson.setName("Walk-in Customer");                    // signerName
inPerson.setEmailAddress("customer@example.com");        // signerEmail
inPerson.setSignerType(DocumentSigner.SignerTypeEnum.IN_PERSON_SIGNER);
inPerson.setHostEmail("agent@yourco.com");               // a user in your BoldSign organization
inPerson.setSignerOrder(2);                              // routingOrder
inPerson.setFormFields(Arrays.asList(field(FormField.FieldTypeEnum.SIGNATURE, 100f, 500f, 200f, 50f, null)));

sendForSign.setSigners(Arrays.asList(signer, inPerson));
sendForSign.setEnableSigningOrder(true);                 // required, or BoldSign signs in parallel
```

### Complete runnable example

Uses Maven dependency `com.boldsign:boldsign-java`. Check Maven Central for the latest version.

```java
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
```

### Things to watch

1. **The host must be in your BoldSign organization.** DocuSign accepts any host email. BoldSign needs `hostEmail` to belong to a user in the sender's organization, so add your agents as users first.
2. **`hostName` is dropped.** There is no matching property. Remove it.
3. **Signing order is opt-in.** `setSignerOrder` is ignored unless you also call `sendForSign.setEnableSigningOrder(true)`.
4. **Send is asynchronous.** `sendDocument` returns a `documentId` before processing finishes. Listen for the `Sent` and `SendFailed` webhooks rather than assuming success.
5. **No `accountId` and no `recipientId`.** The account comes from the API key.
6. **Related types.** A `CertifiedDelivery` recipient maps to `SignerTypeEnum.REVIEWER`. A normal `Signer` uses `SignerTypeEnum.SIGNER`.

### Test checklist

- [ ] Add the host as a user in your BoldSign sandbox organization (https://account.boldsign.com/signup?planId=1076)
- [ ] Send a document with an in-person signer and confirm the `Sent` webhook arrives
- [ ] Sign in as the host and complete the in-person signing session
- [ ] With several signers, check that the in-person signer gets their turn in the right order

Reference: https://developers.boldsign.com
