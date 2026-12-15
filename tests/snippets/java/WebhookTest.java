// Checks WebhookUtility.validateSignature / parseEvent from boldsign-java against the scheme in
// webhooks.md: HMAC-SHA256(secret, t + "." + body), 300 s tolerance.
import com.boldsign.WebhookUtility;
import com.boldsign.model.WebhookEvent;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public class WebhookTest {
    static final String BODY = "{\"event\":{\"eventType\":\"Completed\"},\"data\":{\"object\":\"document\",\"documentId\":\"D1\"}}";
    static int fails = 0;

    static String hmac(String secret, String data) throws Exception {
        Mac m = Mac.getInstance("HmacSHA256");
        m.init(new SecretKeySpec(secret.getBytes("UTF-8"), "HmacSHA256"));
        StringBuilder sb = new StringBuilder();
        for (byte b : m.doFinal(data.getBytes("UTF-8"))) sb.append(String.format("%02x", b));
        return sb.toString();
    }

    static void expect(String name, String header, boolean valid) {
        boolean passed;
        try { WebhookUtility.validateSignature(BODY, header, "sec"); passed = true; }
        catch (Exception e) { passed = false; }
        boolean ok = passed == valid;
        if (!ok) fails++;
        System.out.println((ok ? "ok   " : "FAIL ") + name + ": " + (passed ? "accepted" : "rejected"));
    }

    public static void main(String[] a) throws Exception {
        long t = System.currentTimeMillis() / 1000;
        expect("valid signature", "t=" + t + ", s0=" + hmac("sec", t + "." + BODY), true);
        expect("wrong secret", "t=" + t + ", s0=" + hmac("other", t + "." + BODY), false);
        expect("body HMAC without timestamp", "t=" + t + ", s0=" + hmac("sec", BODY), false);
        long old = t - 3600;
        expect("signature older than 300 s", "t=" + old + ", s0=" + hmac("sec", old + "." + BODY), false);
        WebhookEvent e = WebhookUtility.parseEvent(BODY);
        boolean parsed = "Completed".equals(String.valueOf(e.getEvent().getEventType()));
        if (!parsed) fails++;
        System.out.println((parsed ? "ok   " : "FAIL ") + "parseEvent eventType = " + e.getEvent().getEventType());
        System.exit(fails == 0 ? 0 : 1);
    }
}
