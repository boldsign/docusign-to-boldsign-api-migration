# DocuSign usage in `evals/fixtures`: migration effort summary

I ran the migration skill's scanner over `evals/fixtures`:

```bash
python3 BoldSign/scripts/scan_docusign.py evals/fixtures --format markdown > docusign-scan.md
```

The full report (every hit with file, line, BoldSign equivalent and reference section) is in `docusign-scan.md`. A JSON copy is in `docusign-scan.json`. I also read each flagged file to check the results.

## Headline numbers

- **6 source/config files use DocuSign**, across **5 languages** (C#, Node.js, Python, Java, PHP), plus `.env.example`.
- **5 package manifests** need the DocuSign SDK swapped for BoldSign (`DocuSign.eSign` → `BoldSign.Api`, `docusign-esign` → `boldsign` on npm and PyPI, `docusign-esign-java` → `com.boldsign:boldsign-java`, `docusign/esign-client` → `boldsign/boldsign-php`).
- **116 findings**: 60 `direct`, 51 `change`, 5 `manual`.
- `clean/` (a BoldSign TypeScript file and an unrelated Python file) produced **no false positives**, even though it uses names like `Signer`, `accountId` and `get_document`.

The raw count makes the job look bigger than it is. About 30 of the 60 `direct` hits are repeated `accountId` arguments and SDK import lines, and these go away in bulk once the client is swapped. A better measure is the number of distinct things to rewrite in each file, shown below.

## Effort per file

| File | What it does with DocuSign | Main work | Size |
| --- | --- | --- | --- |
| `node/send.js` | JWT auth, template send with `TemplateRole`, draft (`status: 'created'`), per-envelope `eventNotification`, `createSenderView`, `Witness`, void | Delete JWT token code and use an API key. Change `roleName` to `roleIndex`. Rebuild draft + sender view as `createEmbeddedRequestUrlDocument`. Move the webhook to account level. Change void to `revokeDocument`. **Witness has no BoldSign equivalent** | Largest |
| `python/sign.py` | Signer with anchor tab, CC, **composite templates**, **formula tab**, recipient view, combined PDF download | Change tabs to `formFields` (anchor → text tags or coordinates). Use `cc`. Replace composite templates with multiple-template send / `mergeAndSend`. Rewrite the formula expression by hand. Use `getEmbeddedSignLink` and `downloadDocument` | Large |
| `php/send.php` | Signer with routing order + `client_user_id`, **approve tab**, draft, recipient view, Connect HMAC header | Change routing to `signerOrder` + `enableSigningOrder`. Drop `client_user_id` and use `getEmbeddedSignLink`. **No approve tab, so move it into app logic**. Rebuild the draft flow. Change the HMAC check to `X-BoldSign-Signature` | Medium |
| `csharp/EnvelopeService.cs` | Signer with routing order, anchor + coordinate tab, `InPersonSigner`, send, recipient view | Change `Signer`/`Tabs` to `DocumentSigner` + `formFields` (`bounds` need width and height). `InPersonSigner` becomes `signerType: InPersonSigner` + `hostEmail`. Use `getEmbeddedSignLink`. Drop `FrameAncestors` | Medium |
| `java/Sender.java` | `InPersonSigner` with routing order, `TemplateRole`, draft, send, `getEnvelope` | In-person signer, `roleIndex` and draft flow as above. `getEnvelope` becomes `getProperties` | Medium-small |
| `.env.example` | `DOCUSIGN_ACCOUNT_ID`, `DOCUSIGN_BASE_PATH` (demo) | Replace with `BOLDSIGN_API_KEY`, `BOLDSIGN_WEBHOOK_SECRET`, `BOLDSIGN_BASE_URL` (`https://api.boldsign.com` or `https://eu-api.boldsign.com`) | Trivial |

Per file, the code is small (each file is under 20 lines). The effort depends on the five `manual` items and on behaviour decisions, not on line count. As a rough guide, the mechanical work is about a day per language, plus design time for the items below.

## Needs a decision: no direct equivalent (5 findings, 4 distinct issues)

1. **`node/send.js:15`: `Witness` recipient.** BoldSign has no witness recipient type. You'll need to redesign the flow, for example by adding the witness as an extra ordered signer, if that is legally acceptable for your use case.
2. **`python/sign.py:1,9`: `CompositeTemplate` / `composite_templates`.** Replace with sending from multiple templates, or with template merge-and-send (`POST /v1/template/mergeAndSend`).
3. **`python/sign.py:7`: `formula_tabs`.** Map to a `Formula` form field, but the expression syntax is different and has to be rewritten by hand. The C# reference instead suggests a `Label` with a value calculated before sending. Check against https://developers.boldsign.com before you choose.
4. **`php/send.php:8`: `approve_tabs`.** BoldSign has no equivalent, so this has to move into app logic. Decline is built in, but approve is not.

## Cross-cutting themes

- **Auth:** only Node uses JWT Grant (`requestJWTUserToken`). C# and Python receive a token parameter, and Java and PHP receive a pre-built client or account ID. In every language, auth becomes an API key read from configuration, and every `accountId` parameter is removed.
- **Embedded signing** (`clientUserId` + `createRecipientView`) appears in C#, Python and PHP, and becomes `getEmbeddedSignLink`.
- **Drafts** (`status = "created"`) appear in Node, Java and PHP, and become `createEmbeddedRequestUrlDocument` followed by `draftSend`.
- **Routing order** appears in C#, Python, PHP and Java, and becomes `signerOrder`. Ordering is ignored unless `enableSigningOrder: true` is set.
- **Templates** with `TemplateRole.roleName` appear in Node and Java. Each role name has to be mapped once to a `roleIndex` (1-50) from the template properties.
- **Webhooks:** Node's per-envelope `eventNotification` becomes an account-level BoldSign webhook. PHP's `X-DocuSign-Signature-1` check becomes HMAC verification of `X-BoldSign-Signature` (see `references/webhooks.md`).
- **Send on behalf:** none found.

## Behaviour changes to agree on before coding

1. **Send is asynchronous.** `sendDocument` returns a `documentId` before processing finishes, so you need to handle the `SendFailed` webhook.
2. **Embedded signers get email.** DocuSign suppresses email for `clientUserId` recipients. BoldSign does not unless you set `disableEmails: true`, and that setting applies to every recipient on the send. This affects C#, Python and PHP.
3. **Signing links last until `signLinkValidTill`,** not about 5 minutes and single use. Still generate them on demand.
4. **Signing order is opt-in** (`enableSigningOrder: true`).
5. **In-person host** (`hostEmail`) must be a user in your BoldSign organization. This affects C# and Java.
6. **Rate limits:** use webhooks instead of polling status (Java's `getEnvelope` pattern).

## Suggested order

1. Swap packages and config, set up the client, and remove `accountId` from all five languages plus `.env.example`.
2. Migrate the basic send + signer + form fields (C#, Python, PHP).
3. Migrate routing order, in-person signers and CC.
4. Migrate templates (`roleIndex`) in Node and Java.
5. Migrate embedded signing, sender view and drafts.
6. Migrate status, download and void.
7. Set up webhooks with signature verification.
8. Resolve the 4 manual items, with `TODO(boldsign-migration):` markers in the meantime.

Run every flow against a BoldSign sandbox (https://account.boldsign.com/signup?planId=1076) before going live. After migrating, re-run the scanner with `--fail-on-found` in CI to confirm no DocuSign usage is left.

If you want, I can convert any of these files next. Tell me which language to start with.
