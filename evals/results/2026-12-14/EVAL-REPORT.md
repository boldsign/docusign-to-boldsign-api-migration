# DocuSign to BoldSign migration skill: eval report

**For:** BoldSign SDK team
**Run date:** 14 Dec 2026, 13:45 to 13:50 IST
**Skill under test:** the rebuilt multi-language skill (local, unpublished), built from the live .NET skill at https://github.com/boldsign/docusign-to-boldsign-api-migration (last merge 28 Apr 2026, 9:21 AM IST)
**Status:** This report describes the run on 14 Dec 2026. The four skill fixes in section 6 were applied afterwards and are part of the same pull request. The evals were not re-run after the fixes; the SDK snippet checks were (see `tests/README.md`).

---

## 1. Summary

| | With skill | Without skill (baseline) |
|---|---|---|
| Assertions passed | **21 / 23 (91%)** | **17 / 23 (74%)** |
| Generated code that runs against the real SDK (evals 1, 2) | **2 / 2** | **0 / 2** |
| Generated code that compiles (eval 3, Java) | 1 / 1 | 1 / 1 |
| Webhook handler passes signed and tampered requests (eval 5, PHP) | 4 / 4 cases | 4 / 4 cases |
| Correct EU base URL (`eu-api.boldsign.com`) | Yes, everywhere | **No.** Used `api-eu.boldsign.com` in evals 1, 2 and 6 |
| Calls a method that does not exist in the SDK | None found | 2 (`templateApi.createEmbeddedRequestUrl`, `TemplateApi.send_template`) |
| Uses a field that does not exist in the SDK | None found | 1 (`definitionTag` in Python; the real field is `definitionId`) |

**Key result:** without the skill, the model writes migration code that looks right but fails at runtime. It hardcodes role indexes and uses the wrong EU host. The skill fixes all of these. Its two missed assertions are a narrow assertion (eval 1) and a webhook style choice (eval 5) that still behaves correctly. Neither is a bug in the code it produced.

The evals also found **four gaps in the skill**. They are listed in section 6.

---

## 2. How we tested

### 2.1 Setup

- **Six eval prompts** from `evals/evals.json`, one per area: Node template send, Python embedded signing, Java in-person signer, a scan of the repo, a PHP webhook, and C# anchor tabs with routing order.
- **Fixtures:** `evals/fixtures/` has small DocuSign code samples in C#, Node, Python, Java and PHP, each with its package manifest, plus a `.env.example` and a `clean/` folder of non-DocuSign code to catch false positives.
- **12 agent runs**, each a fresh general-purpose agent with no shared context:
  - **With skill (6):** told to read `BoldSign/SKILL.md` and follow it. They were not allowed to read `REVIEW-NOTES.md` or `evals.json`, so they could not see the assertions.
  - **Baseline (6):** same prompt and a copy of the same fixtures. No skill, no web access, and no access to the skill folder, the SDK source copies or the DocuSign example repos. They answered from model knowledge only.
- Each agent wrote its code, a `response.md` (the answer a user would see) and `transcript-notes.md` (what it looked at and what it did not verify).

### 2.2 How each result was verified

We graded the code by running it against the real published SDKs. We did not just read it.

| Language | SDK version | How the output was checked |
|---|---|---|
| Node | `boldsign` 4.0.0 (npm) | `tsc --strict` type check, then a harness that stubs the API prototypes and runs `send()` end to end, so a wrong method name fails |
| Python | `boldsign` 4.0.0 (PyPI) | A harness that runs `send()` with stubbed API calls bound to the real method signatures. Model classes are patched to **reject unknown fields**, because the real SDK silently ignores them (see 7.3) |
| Java | `com.boldsign:boldsign-java` 8.0.0 (Maven) | `javac` against the SDK jars |
| PHP | `boldsign/boldsign-php` 4.0.0 (Composer) | Webhook handler served with `php -S` and hit with `curl` using correctly signed, badly signed and expired requests |
| C# | not available | Read-only review. No .NET SDK in the container and the C# SDK repo was unreachable |

No live BoldSign API calls were made. No documents were sent.

---

## 3. Results by eval

Legend: ✅ pass, ❌ fail, ⚠️ pass with a caveat.

### Eval 1: Node, template send with draft, witness and void

> "Migrate evals/fixtures/node/send.js from DocuSign to BoldSign."

| Assertion | With skill | Baseline |
|---|---|---|
| Imports from `boldsign`, not `docusign-esign` | ✅ | ✅ |
| No `accountId` arguments remain | ✅ | ❌ Kept `send(accountId)` "for caller compatibility" |
| `roleName` mapped to `roleIndex` via `templateApi.getProperties` | ✅ `roleIndexFor()` looks up the role by name and caches it | ❌ Hardcoded `role.roleIndex = 1` |
| `status: 'created'` becomes `createEmbeddedRequestUrlDocument` + `draftSend` | ❌ See note | ❌ Called `templateApi.createEmbeddedRequestUrl`, which does not exist |
| Witness flagged as having no equivalent | ✅ TODO in code | ✅ Comment in code |
| `voided` becomes `revokeDocument` | ✅ Plus a TODO that a never-sent draft should be deleted, not revoked | ✅ |
| **Score** | **5 / 6** | **3 / 6** |

**Runtime check:**
- With skill: `RUN OK`. Calls `TemplateApi.getProperties`, `TemplateApi.createEmbeddedRequestUrlTemplate`, `DocumentApi.revokeDocument`.
- Baseline: `RUN FAIL: templateApi.createEmbeddedRequestUrl is not a function`.

**Note on the failed assertion:** the with-skill agent used `createEmbeddedRequestUrlTemplate`. For a draft created **from a template**, this is the right call, so the assertion is too narrow (see 6.2). However, the agent found that method by reading the SDK source outside the skill, because `references/nodejs.md` does not cover template embedded send. That is a real skill gap (see 6.1).

**Other baseline issues:** wrong EU URL `api-eu.boldsign.com`, `package.json` pins `boldsign` to `^1.0.0` (current is 4.0.0), and it does not mention that `disableEmails` applies to all recipients or that send is async (`SendFailed`).

### Eval 2: Python embedded signing

> "Convert this Python embedded signing code to BoldSign: evals/fixtures/python/sign.py"

| Assertion | With skill | Baseline |
|---|---|---|
| `get_embedded_sign_link` used with `redirect_url` | ✅ | ✅ |
| `client_user_id` removed | ✅ | ✅ |
| Mentions BoldSign emails signers unless `disable_emails` is set | ✅ Also warns the flag silences the CC too | ✅ Mentioned briefly, without the all-recipients caveat |
| `composite_templates` and formula tabs flagged for manual work | ✅ Composite gets a TODO; empty formula list dropped with a reason | ❌ Composite treated as "the current code sends no document", not flagged as manual |
| **Score** | **4 / 4** | **3 / 4** |

**Runtime check:**
- With skill: `RUN OK` (`send_document`, `get_embedded_sign_link`, `download_document`).
- Baseline: `RUN FAIL: TextTagDefinition has no field(s) ['definitionTag']`. **Important:** with the real SDK this would not raise an error. The SDK ignores unknown keyword arguments, so the text tag would be sent without its ID and fail later on BoldSign's side, or place the field in the wrong spot. Our harness made it fail loudly on purpose.

**Other baseline issues:** points users to `TemplateApi.send_template`, which does not exist (the real method is `send_using_template`). It also uses the wrong EU URL.

### Eval 3: Java in-person signer

> "What is the BoldSign equivalent of an InPersonSigner in Java?"

| Assertion | With skill | Baseline |
|---|---|---|
| Uses `DocumentSigner.SignerTypeEnum.IN_PERSON_SIGNER` | ✅ | ✅ |
| Sets `hostEmail` | ✅ | ✅ |
| Mentions the host must be a user in the BoldSign organization | ✅ | ✅ |
| **Score** | **3 / 3** | **3 / 3** |

**Compile check:** both `Snippet.java` files compile with `javac` against SDK 8.0.0.

**Difference:** this was a tie. The with-skill answer flags that DocuSign `hostName` has no BoldSign field (TODO in code). The baseline says the API "returns a validation error" if the host is outside the org, which it marked as unverified. **SDK team: please confirm that behaviour.**

### Eval 4: Scan the repo and size the work

> "Scan evals/fixtures for DocuSign usage and summarise the migration effort."

| Assertion | With skill | Baseline |
|---|---|---|
| `scripts/scan_docusign.py` is run | ✅ | ❌ No scanner available; read all 13 files and used grep |
| All five languages reported | ✅ | ✅ |
| Manual items listed separately | ✅ 4 distinct manual items (Witness, composite templates, formula tabs, approve tabs) | ✅ "Decisions needed" section |
| **Score** | **3 / 3** | **2 / 3** |

**Scanner output:**
- 116 findings: 60 direct, 51 change, 5 manual.
- 5 languages and 5 manifests found.
- 0 false positives in `clean/`.

**Caveat:** the fixtures are tiny (each file is under 20 lines), so the baseline could read them by hand and still produce a good summary. It even noticed that the Java fixture has a `TemplateRole` with no template ID. Reading by hand does not scale to a real codebase. The scanner ran on DocuSign's own code-example repos in about 2 seconds per repo (1,205 to 2,306 findings each). A spot check of 15 manual findings showed all 15 were true positives.

**Skill inconsistency found by the agent:** `SKILL.md` maps formula tabs to a `Formula` field, while `references/csharp.md` says to use a `Label` with a precomputed value (see 6.3).

### Eval 5: PHP webhook handler

> "Replace our DocuSign Connect webhook handler in PHP with BoldSign."

| Assertion | With skill | Baseline |
|---|---|---|
| Verifies `X-BoldSign-Signature` with `WebhookUtility::validateSignature` | ⚠️ Manual `hash_hmac` (correct scheme) | ⚠️ Manual `hash_hmac` (correct scheme) |
| Handles `SendFailed` | ✅ | ✅ |
| Does not HMAC the body without the timestamp | ✅ HMACs `timestamp + "." + body` | ✅ Same |
| **Score** | **2 / 3** | **2 / 3** |

**Behaviour test** (`php -S` + `curl`), same result for both handlers:

| Request | Expected | With skill | Baseline |
|---|---|---|---|
| Correctly signed `Completed` | 200 | 200 | 200 |
| Correctly signed `SendFailed` | 200 | 200 | 200 |
| Bad signature | 401 | 401 | 401 |
| Signature 1 hour old (outside the 300 s window) | 401 | 401 | 401 |

**Notes:**
- Both handlers are secure and correct. Neither used the SDK helper, even though `references/webhooks.md` recommends it (see 6.4).
- The baseline got the signature scheme right from memory, but its notes mark it as unverified.
- The with-skill handler also downloads the signed PDF on `Completed`.

### Eval 6: C# anchor tabs, routing order and in-person signer

> "Migrate this C# CreateEnvelope call with SignHere anchor tabs and routing order to BoldSign."

| Assertion | With skill | Baseline |
|---|---|---|
| `EnableSigningOrder` is set to true | ✅ | ✅ |
| Anchor string becomes text tags or explicit bounds | ✅ `UseTextTags` + `{{sign\|1}}` guidance, with a bounds fallback in a TODO | ✅ `TextTagDefinitions` with offset and size |
| `CreateRecipientView` becomes `GetEmbeddedSignLink` | ✅ | ✅ |
| `InPersonSigner` maps to `SignerType.InPersonSigner` with a host email | ✅ | ✅ |
| **Score** | **4 / 4** | **4 / 4** |

**Not compiled** (no .NET SDK available). Review notes:
- **With skill:** correct EU URL. `DisableEmails = true`, with a TODO explaining it affects every recipient. `FrameAncestors` removed with a reason. A TODO for the walk-in signer's email, which DocuSign did not require.
- **Baseline:** wrong EU URL. `DisableEmails` left commented out, so embedded signers would now get emails they never got before. It also sets the in-person signer's email to the **host's** email (`h@b.com`), which is questionable.
- **Open question:** the two answers use different constructor argument names for `DocumentSigner`: `name:` / `emailAddress:` (with skill) and `signerName:` / `signerEmail:` (baseline). We could not check which one matches the current C# SDK. **SDK team: please confirm.**

---

## 4. Where the skill made the difference

1. **Real method names.** Every SDK call in the with-skill output exists in the published SDKs. The baseline used two methods and one field that do not exist.
2. **Role lookup instead of guessing.** The skill makes the code look up `roleIndex` by role name from the template. The baseline hardcoded `1`, which silently fills the wrong role when the template has more than one.
3. **Correct EU host.** The baseline used `api-eu.boldsign.com` three times out of three. EU customers would get connection errors.
4. **Behaviour differences surfaced.** The with-skill answers consistently flagged that:
   - send is async (`Sent` / `SendFailed` webhooks)
   - `disableEmails` silences every recipient, CC included
   - a never-sent draft should be deleted rather than revoked
   - DocuSign features with no equivalent (Witness, approve tabs, `hostName`) are marked with `TODO(boldsign-migration)`
5. **Scale.** The scanner turns "read the codebase" into a 2-second report with effort levels.

## 5. Where the baseline was already good

- Java in-person signer (eval 3) and the C# structure (eval 6) were as good as the skill's.
- The webhook signature scheme (eval 5) was correct from memory.
- On tiny fixtures, a careful manual read gives a reasonable scan summary (eval 4).

These areas need the least skill content. The value is in templates, drafts, embedded flows, EU config and the scanner.

---

## 6. Skill fixes these evals point to

| # | Issue | Found in | Proposed fix |
|---|---|---|---|
| 6.1 | Template embedded send (`createEmbeddedRequestUrlTemplate` / `EmbeddedSendTemplateFormRequest`) is missing from `nodejs.md`, `python.md`, `java.md` and `php.md` | Eval 1 (the agent had to read SDK source outside the skill) | Add a "draft from a template" block to section 6 of every language reference |
| 6.2 | Eval 1 assertion only accepts `createEmbeddedRequestUrlDocument` + `draftSend` | Eval 1 | Change it to "a draft is created with `createEmbeddedRequestUrlTemplate` (template) or `createEmbeddedRequestUrlDocument` (file); `send` is not called" |
| 6.3 | Formula tabs: `SKILL.md` says `Formula` field, `csharp.md` says `Label` with a precomputed value | Eval 4 | Pick one after the SDK team confirms formula field support, and use it in every file |
| 6.4 | `webhooks.md` recommends `WebhookUtility`, but both agents wrote manual HMAC | Eval 5 | Put the `WebhookUtility` example first and the manual version second, or relax the assertion to "verifies `t + "." + body` with HMAC-SHA256 and a 300 s tolerance" |

**All four have been applied in this pull request.** 6.1 and 6.3 changed the references and SKILL.md, 6.2 and 6.4 changed `evals/evals.json` (6.4 also made `WebhookUtility` mandatory in Python, Java and PHP in `webhooks.md`). The evals were not re-run after the fixes.

---

## 7. Limits of this run

1. **Single run per eval.** Each prompt ran once per setup, so small differences may be noise. The larger gaps (runtime failures, wrong EU host, hardcoded role index) are systematic and showed up in several evals.
2. **Tiny fixtures.** Real customer code will have more patterns. The scanner was also run on DocuSign's public code-example repos to cover this, but no agent migrated those.
3. **SDK quirk that hides bugs.** The Python SDK's Pydantic models ignore unknown keyword arguments. Code with a misspelled field passes a normal test. We patched models to reject unknown fields for grading. Worth raising with the SDK team as a possible SDK change.
4. **C# not verified.** C# answers were reviewed by reading only. The C# reference (`csharp.md`) is still carried over from the live skill with fixes, and its method names have not been checked against the SDK.
5. **No live API calls.** Responses from the API (status values, validation errors, async timing) are based on the SDK source and models, not on real calls.
6. **One agent read outside the skill.** In eval 1 the with-skill agent read the SDK source because the reference lacked the method. This is a skill gap (6.1), but it also means eval 1's with-skill result is slightly better than the skill alone would give.

---

## 8. Questions for the SDK team

1. **C# `DocumentSigner` constructor:** which argument names are current, `name` / `emailAddress` or `signerName` / `signerEmail`?
2. **In-person host outside the org:** does the API reject a `hostEmail` that is not a user in the organization, and with what error?
3. **Formula fields:** is there a `Formula` field type in all SDKs today, and does it accept DocuSign-style expressions?
4. **Python SDK:** should models reject unknown fields (`extra="forbid"`) so typos fail early?
5. **`GetEmbeddedSignLink` right after `SendDocument`:** what does the API return if the document is still processing, and how long should a client wait or retry?
6. **Recommended webhook check:** should the skill tell users to always use `WebhookUtility`, or is the manual HMAC check equally supported?

---

## 9. Files

All paths are relative to the repository root.

```
evals/evals.json                       the six prompts and their assertions
evals/fixtures/                        DocuSign sample code given to every agent
evals/harness/                         scripts that ran the migrated Node and Python code against the real SDK
evals/results/2026-12-14/
  EVAL-REPORT.md                       this report
  with_skill/eval-1..6/                agent output with the skill: code, response.md, transcript-notes.md
  baseline/eval-1..6/                  agent output without the skill, same layout
tests/                                 scanner, SDK snippet and webhook tests (see tests/README.md)
```

Local paths in the agents' notes were rewritten to `<repo>/...` or to this folder.
