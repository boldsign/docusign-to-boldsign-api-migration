## DocuSign scan of `evals/fixtures`: summary

I read all 13 files under `evals/fixtures` and grepped them for DocuSign identifiers. This was a static scan only, with no API calls. The full line-by-line report is in `scan-report.md`.

### What's there
- **5 language stacks use the DocuSign eSign SDK:**
  - C#: `DocuSign.eSign` 6.8.0
  - Java: `docusign-esign-java` 6.0.0
  - Node: `docusign-esign` ^8
  - PHP: `docusign/esign-client` ^7
  - Python: `docusign-esign` 3.25.0
- That comes to **5 manifests, 5 source files and `.env.example`**. The env file has `DOCUSIGN_ACCOUNT_ID` and `DOCUSIGN_BASE_PATH`. `DOCUSIGN_INTEGRATION_KEY` is used in node but isn't listed there.
- **`clean/` has no DocuSign usage.** `boldsign_send.ts` already uses the BoldSign SDK; its only "docusign" match is the string `'not docusign'`. `other.py` just uses generic names like `Signer` and `get_document`.

### Features in use
- **Common to most files:**
  - Create/send envelope (all 5)
  - Demo base URL hardcoded (all 5)
  - Embedded signers via `clientUserId` (4)
  - Routing order (4)
  - Embedded signing view (3)
  - Anchor-based sign-here tabs (3)
  - Draft `status: "created"` (3)
- **Less common, and harder:**
  - In-person signer (C#, Java)
  - Template roles (Java, Node)
  - Embedded **sender** view (Node)
  - Void (Node)
  - Witness (Node)
  - CC recipient (Python)
  - Composite templates (Python)
  - Formula tabs (Python)
  - Approve tabs (PHP)
  - `frameAncestors` (C#)
  - Combined PDF download (Python)
  - Status poll (Java)
- **Auth and webhooks:**
  - JWT Grant auth (Node)
  - Per-envelope `eventNotification` webhook (Node)
  - `X-DocuSign-Signature-1` HMAC header read (PHP)

### Effort
| File | Effort |
|---|---|
| `node/send.js` | High: JWT, template send, sender view, witness, webhook, void |
| `python/sign.py` | Medium-High: composite templates, formula tabs |
| `csharp/EnvelopeService.cs` | Medium: in-person signing, anchors, iframe ancestors |
| `php/send.php` | Medium: approve tabs, webhook signature verification |
| `java/Sender.java` | Low-Medium |
| 5 manifests and `.env.example` | Low |

**Overall: medium.** There are only about 60 lines of DocuSign code, but they span 5 stacks and a long tail of DocuSign-specific features. I estimate **3-5 dev-days** to port and unit-test, plus time to check the unclear mappings in the target's sandbox.

### Decisions needed before starting
1. **Composite templates, formula tabs, approve tabs and witness recipients** may have no 1:1 equivalent on the target platform. Confirm whether the target supports them, or redesign.
2. **Auth:** replace JWT Grant with the target's API key or OAuth flow, and rename the env vars.
3. **Webhooks:** rewrite both the event registration (Node) and the signature verification (PHP) for the target's model. The PHP fixture reads the header but never actually verifies it.
4. **Downstream code:** envelope IDs, the `sent`/`created`/`voided` statuses and the `"combined"` document ID will need mapping wherever they're stored or checked.
5. **Java bug:** `java/Sender.java` builds a `TemplateRole` but never sets a `templateId`. Confirm what it was meant to do before porting it.
6. **Base URLs:** take the hardcoded `demo.docusign.net` URLs out of the code and into config while you migrate.

If BoldSign is the target (`clean/` suggests it), I can draft the per-file rewrites next.
