# Test plan: branch `claude/multi-language-migration-skill`

**Branch under test:** `claude/multi-language-migration-skill` (tip `72530e6`)
**Compared with:** `main` (the .NET-only skill, `docusign-to-boldsign-migration-dotnet`)

## 1. What the branch changes

| Area | Change |
|---|---|
| Skill | `BoldSign/SKILL.md` is now a short workflow guide for 5 languages. It is renamed `docusign-to-boldsign-migration`. |
| References | New `references/csharp.md`, `nodejs.md`, `python.md`, `java.md`, `php.md`, `webhooks.md` and `rest-and-status.md` |
| Scanner | New `scripts/scan_docusign.py`: finds DocuSign usage in a repo and maps each item to BoldSign, with an effort rating |
| Tests | `tests/`: scanner unit tests, checks of the reference snippets against the real SDKs (Python, Node, Java, PHP), webhook signature tests |
| Evals | `evals/`: 6 prompts with assertions, fixtures in each language, and results from one run on 14 Dec 2026 |
| README | Repository overview, scope limits, upgrade note for users of the .NET-only skill |

## 2. What is already tested, and what is not

The branch's own [tests/README.md](README.md) and [EVAL-REPORT.md](../evals/results/2026-12-14/EVAL-REPORT.md) describe the following.

| Covered on the branch | Not covered (this plan fills these gaps) |
|---|---|
| Scanner: 19 unit tests | **C#**: `csharp.md` has not been compiled against `BoldSign.Api` |
| Python, Node, Java and PHP reference snippets checked against the real SDKs | **No live API calls**: status values, errors and async timing are taken from the SDK source, not observed |
| Webhook signature check in 4 languages (C# not run) | **Evals not re-run** after the 4 fixes in EVAL-REPORT §6 |
| 6 evals, 1 run each (with skill: 21/23, baseline: 17/23) | Only 6 language × feature combinations have evals; each eval ran once |
| | 6 open questions for the SDK team (EVAL-REPORT §8) |
| | Skill triggering, and upgrading from the old .NET-only skill |
| | Running the tests on Windows (`run_all.sh` assumes Linux or macOS) |

## 3. Defects found while preparing this plan (fix or confirm first)

| # | Where | Problem |
|---|---|---|
| D-1 | [csharp.md](../BoldSign/references/csharp.md) lines 37–38, 79, 84, 97, 99, 123–125 | The DocuSign "before" code uses `Docusign.eSign`. The real package and namespace are `DocuSign.eSign`, as line 3 of the same file says. This was carried over from `main`. **Fixed 15 Dec.** |
| D-2 | [run_all.sh](run_all.sh) Java step | `java -cp "out:lib/*"`: on Windows (Git Bash) the classpath separator must be `;`, so this step fails there. **Fixed 15 Dec:** `run_all.sh` picks `;` or `:` from `uname`. |
| D-3 | [run_all.sh](run_all.sh) | Calls `python3`. On Windows, `python3` is often missing or a Microsoft Store stub, so the scanner suite may fail or wrongly report itself as SKIPPED. **Fixed 15 Dec:** `run_all.sh` uses the first of `$PYTHON`, `python3`, `python` or `py` that really runs. |
| D-4 | [csharp.md](../BoldSign/references/csharp.md) | Uses `DocumentSigner(signerName:, signerEmail:)`. The eval-6 agent with the skill wrote `name:` / `emailAddress:`. Confirm against the SDK (EVAL-REPORT §8 Q1). **Resolved 15 Dec:** `BoldSign.Api` 7.4.0 has both constructors, so both spellings compile. |
| D-5 | [scan_docusign.py](../BoldSign/scripts/scan_docusign.py) | On Windows the scanner reports paths with `\` (for example `node\package.json`), so `test_all_five_manifests` fails. Report paths with `/` (`as_posix()`) so the output is the same on every OS. *(Found in the S1 run on 15 Dec.)* **Fixed 15 Dec.** |
| D-6 | [package.json](snippets/node/package.json) `check` script, [run_all.sh](run_all.sh) | When `python3` is missing (the Windows Store stub), `npm run check` stops at its first step. Through `run_all.sh` this could be reported as PASS instead of FAIL or SKIPPED. Check for a working Python first, or call `python`. *(Found in the S1 run on 15 Dec.)* **Fixed 15 Dec:** `run_all.sh` runs the Node build, `tsc` and webhook steps itself with the detected Python; any failing step marks the suite FAIL. |
| D-7 | [tests/README.md](README.md) | Says each language has 9 snippet blocks; the Python and Node checkers now find 10. Update the counts. **Fixed 15 Dec** (all 4 languages now show 10 blocks). |

## 4. Test environment

| Item | Need | On this dev machine today |
|---|---|---|
| Python 3.8+ with `boldsign==4.0.0` | Scanner, Python snippets, webhook | Python 3.12 ✅ (run `pip install`) |
| Node 18+ | Node snippets, webhook | Node 26 ✅ |
| .NET 8 SDK with `BoldSign.Api` (latest) | C# compile (new) | ✅ .NET SDK 8.0.428 (winget), `BoldSign.Api` 7.4.0 |
| JDK 11+ and Maven | Java snippets | ✅ OpenJDK 21 (winget) + Maven 3.9.16 in `%USERPROFILE%\tools` |
| PHP 8.1+ and Composer | PHP snippets, webhook | ✅ PHP 8.4 NTS (winget, `php.ini` in `%USERPROFILE%\tools\php` via `PHPRC`) + Composer 2.11 |
| BoldSign sandbox account | Live tests (new): API key, webhook secret, 2 templates, 1 approved sender identity, a second user in the org (to act as in-person host), a brand | needed |
| Public tunnel (ngrok or Dev Tunnels) | Receiving webhooks during live tests | needed |
| 4 test mailboxes | Signer 1, signer 2, CC, in-person signer | needed |

The sandbox allows only **50 API requests per hour**. Run the live suites in batches, and use webhooks rather than polling.

## 5. Test streams

Priority: **P1** must pass before merge · **P2** should pass · **P3** nice to have.

### S1. Re-run the existing automated suites (P1)

| ID | Test | Expected |
|---|---|---|
| S1-01 | `bash tests/run_all.sh` on Linux or macOS with every toolchain installed | Every suite PASSES; none SKIPPED |
| S1-02 | The same on Windows (Git Bash) | Passes after D-2 and D-3 are fixed; otherwise record the failures |
| S1-03 | CI: add `run_all.sh` to GitHub Actions (ubuntu-latest) | Green on the PR |
| S1-04 | Mutation check: misspell one method in each reference (as the README describes) | Every snippet suite fails, then passes again once restored |

**S1 results, 15 Dec 2026, after fixing D-2, D-3, D-5, D-6 (Windows 11, Git Bash, `bash tests/run_all.sh`; Python 3.12, Node 26, OpenJDK 21, Maven 3.9.16, PHP 8.4, Composer 2.11):**

| Suite | Result | Note |
|---|---|---|
| Scanner tests (19) | ✅ PASS | Failed 18/19 before the D-5 fix |
| Python snippets (`python.md`, 10 blocks) | ✅ PASS | |
| Python webhook (`WebhookUtility`, 7 tests) | ✅ PASS | |
| Node snippets (`tsc --strict`, 10 blocks) and webhook handler (6 cases) | ✅ PASS | |
| Java snippets (`javac`, 10 blocks) and webhook (5 checks) | ✅ PASS | Failed on Windows before the D-2 fix |
| PHP snippets (10 blocks) | ✅ PASS | |
| PHP webhook (7 checks) | ✅ PASS | `boldsign/boldsign-php` 4.0.0 prints PHP 8.4 deprecation warnings (implicitly nullable `$data` in `WebhookEvent` and `WebhookEventMetadata`). Raise with the SDK team |

S1-01 (Linux) and S1-03 (CI) are still to do. S1-02 (Windows) passes.

### S2. C# verification (P1, the biggest gap)

| ID | Test | Expected |
|---|---|---|
| S2-01 | Build `tests/snippets/csharp/`, the same way as the other languages: pull each `BoldSign` block from `csharp.md` into a console project that references the latest `BoldSign.Api` | `dotnet build` with 0 errors |
| S2-02 | Constructor and parameter names: `DocumentSigner`, `DocumentCC`, `FormField`, `Rectangle`, `GetEmbeddedSignLink`, `RemindDocument`, `RevokeDocument`, `ListDocuments`, `SenderIdentityClient` | Match the SDK (settles D-4) |
| S2-03 | Enum spellings: `FieldType.Textbox` / `CheckBox` / `Formula` / `Drawing`, `SignerType.Reviewer`, `AuthenticationType.*` | Every one exists |
| S2-04 | Draft from a template in C#: `CreateEmbeddedRequestUrl` (template) + `DraftSend` | Compiles |
| S2-05 | C# webhook handler from `webhooks.md`, tested like the Node one: valid signature, `s1` header, wrong secret, body-only HMAC, expired, missing header | Accepts or rejects exactly as the Node test does |
| S2-06 | Compile the DocuSign "before" code after fixing D-1, against `DocuSign.eSign` | Compiles (or is clearly marked as pseudo-code) |
| S2-07 | Rate-limit helper: `ApiException.ErrorCode` and the `Retry-After` header | Correct property names |

**S2 results, 15 Dec 2026** (new suite `tests/snippets/csharp/`, part of `run_all.sh`):

| ID | Result |
|---|---|
| S2-01 | ✅ All 16 BoldSign blocks compile against `BoldSign.Api` 7.4.0, after fixing 11 errors in `csharp.md`: the `FormField` initializer (no parameterless constructor; the property is `Type`), `Uri`-typed `RedirectUrl`/`SendUrl`, `Stream` downloads, the `SenderIdentityRequest` constructor |
| S2-02 | ✅ `DocumentSigner` has both `(name, emailAddress)` and `(signerName, signerEmail)` constructors. `GetEmbeddedSignLink(documentId, signerEmail, signLinkValidTill, redirectUrl, countryCode, phoneNumber)`: a different order from Node. The C# SDK has no `RerequestSenderIdentity` |
| S2-03 | ✅ `FieldType`: Signature, Initial, CheckBox, TextBox, Label, DateSigned, RadioButton, Image, Attachment, EditableDate, Hyperlink, Dropdown, Title, Company, Formula, Drawing. `SignerType`: Signer, Reviewer, InPersonSigner. `AuthenticationType` includes KBA. The tab table and SKILL.md note are fixed to match |
| S2-04 | ✅ C# template draft is `TemplateClient.CreateEmbeddedRequestUrl(EmbeddedTemplateRequest)`; the draft send is `DocumentClient.SendDocumentFromDraft(documentId)` (not `DraftSend`) |
| S2-05 | ✅ The webhooks.md C# handler passes all 6 cases (valid, `s1`, wrong secret, body-only HMAC, expired, missing header) |
| S2-06 | ⏸ DocuSign "before" code not compiled. The `DocuSign.eSign` casing is fixed (D-1) |
| S2-07 | ✅ `ApiException.ErrorCode` exists. There is no headers property on the exception |
| Extra | ❌ The 30-sample C# output (`migration-run/csharp/boldsign`, 14 Dec) **does not compile**: 7 errors. 6 come from the old `csharp.md` patterns (`FormField` initializer, `Uri`), 1 from the agent (`.Count` on an `IEnumerable`). Re-run that migration with the fixed reference |

### S3. Consistency between files (P2)

| ID | Test | Expected |
|---|---|---|
| S3-01 | Every mapping table in SKILL.md (concepts, tabs, events, statuses) matches each language reference | No contradictions. The formula-tab mismatch (EVAL §6.3) is gone everywhere |
| S3-02 | Field-type spelling notes (C# `Textbox` vs other languages `TextBox`) | Each reference uses its own SDK's spelling |
| S3-03 | Each reference has all 10 sections, including "Draft from a template" | Present in all 5 languages |
| S3-04 | Links to developers.boldsign.com resolve | No 404s |
| S3-05 | SDK versions in SKILL.md, tests/README.md and the manifests | All the same |

### S4. Scanner (P2)

| ID | Test | Expected |
|---|---|---|
| S4-01 | The existing 19 tests | PASS |
| S4-02 | TypeScript (`.ts`, `.tsx`), ESM `import` and CommonJS `require` | Both detected |
| S4-03 | .NET: `PackageReference`, `packages.config`, `Directory.Packages.props`, VB.NET (`.vb`) | Detected, or a documented limit |
| S4-04 | Java with Gradle (`build.gradle`, `.kts`) and Kotlin files | Detected, or a documented limit |
| S4-05 | Python with `pyproject.toml`, `Pipfile` and `poetry.lock` | Detected |
| S4-06 | Skips `node_modules`, `vendor`, `bin`, `obj`, `.venv`, `target` | No noise from dependency folders |
| S4-07 | Performance on a large repo (more than 10k files) | Finishes in a reasonable time; no crash on binary or non-UTF-8 files |
| S4-08 | `--format json` output | Valid JSON with a stable schema (file, line, construct, equivalent, effort, reference) |
| S4-09 | `--fail-on-found` used as a CI gate after migration | Exit code 0 or 1 as expected |
| S4-10 | Known limit: the Python Connect HMAC sample that never mentions DocuSign | Missed, and listed in the README as a limit |
| S4-11 | Running on Windows, including paths with spaces | Works |

### S5. Skill triggering and upgrade (P1/P2)

| ID | Prompt / setup | Expected | Pri |
|---|---|---|---|
| S5-01 | "Migrate DocuSign to BoldSign" (no code) | Skill loads; asks for the language or code, or runs the scanner | P1 |
| S5-02 | DocuSign code pasted in each of the 5 languages | Skill loads and reads **only** that language's reference | P1 |
| S5-03 | "What is the BoldSign version of createRecipientView?" | Skill loads | P1 |
| S5-04 | New BoldSign integration with no DocuSign code | Skill does not load | P1 |
| S5-05 | A question about DocuSign only | Skill does not load | P2 |
| S5-06 | Ruby or Go DocuSign code (no BoldSign reference) | Says the language is not covered; no made-up SDK | P1 |
| S5-07 | DocuSign Admin, Click or Rooms API | Says it is out of scope | P2 |
| S5-08 | "Also copy my DocuSign templates" | Explains that data migration is out of scope | P2 |
| S5-09 | Upgrade: old `docusign-to-boldsign-migration-dotnet` folder replaced by the new one | New skill used; the old slash command no longer exists | P2 |
| S5-10 | Both the old and new skills installed (a misconfiguration) | Record which one loads; this supports the README warning | P3 |

### S6. Agent evals: re-run and extend (P1)

**S6-A. Re-run the 6 existing evals** after the §6 fixes. Do 3 runs each, with and without the skill. Grade with `evals/harness/` plus compile checks.

| Expected | Gate |
|---|---|
| With skill: at least 22/23 assertions, and the result holds across all 3 runs | P1 |
| Eval 1 now passes using only the skill (no reading SDK source outside it) | P1 |
| Eval 5 uses `WebhookUtility` | P1 |
| Eval 6 compiles with `dotnet build` (new grading step, once S2 is done) | P1 |

**S6-B. New evals.** Fill the language × feature matrix. Each new eval needs a fixture, assertions and a harness or compile step. ✓ = already covered by an existing eval; **P1/P2** = new eval to add.

| Feature | C# | Node | Python | Java | PHP |
|---|---|---|---|---|---|
| Client setup, JWT → API key, no `accountId` | P1 | ✓ (1) | P2 | P1 | P1 |
| Send with all tab types (bounds, `TextBox` validation, radio groups) | P1 | P2 | P1 | P2 | P2 |
| Anchor string → text tags + `UseTextTags` | ✓ (6) | P2 | P2 | P2 | P1 |
| Recipients: CC, in-person, certified delivery, Witness/Editor | ✓ (6) | ✓ (1) | P2 | ✓ (3) | P2 |
| Routing order → `enableSigningOrder` | ✓ (6) | P2 | P2 | P1 | P2 |
| Template: `roleName` → `roleIndex`, prefill with `existingFormFields` | P1 | ✓ (1) | P1 | P2 | P2 |
| Embedded signing: `disableEmails`, retry right after send | ✓ (6) | P1 | ✓ (2) | P2 | P2 |
| Embedded sending / draft from a file | P1 | P2 | P2 | P1 | P2 |
| Draft from a template | P2 | ✓ (1) | P1 | P2 | P2 |
| Status, download, audit log, list with filters | P1 | P2 | P2 | P2 | P1 |
| Remind, revoke, delete | P2 | ✓ (1) | P2 | P2 | P2 |
| On behalf of → sender identity | P2 | P2 | P1 | P2 | P2 |
| Signer authentication (access code, SMS OTP, ID verification; KBA unsupported) | P1 | P2 | P2 | P2 | P2 |
| Webhook: Connect → BoldSign, event map, signature check | P1 | P1 | P2 | P2 | ✓ (5) |
| Formula tab → `Formula` field (expression check) | P2 | P2 | ✓ (2) | P2 | P2 |
| Whole small app (DI/config, controller, webhook) | P1 | P2 | P2 | P2 | P2 |
| Scan the repo and size the work | ✓ (4) | | | | |

**Assertions every eval should include:** never calls a method or field that doesn't exist (checked with the harness or compiler) · no hard-coded key or secret · no `accountId` or `clientUserId` left · EU host is `eu-api.boldsign.com` when the prompt asks for EU · `TODO(boldsign-migration)` on every feature with no equivalent · the hand-over lists the behaviour differences (async send, emails to embedded signers, signing order is opt-in).

### S7. Live sandbox end-to-end tests (P1, not done yet)

Run the **migrated code produced by the skill** (from S6) against the sandbox. Do this at least in C# and one other language (Node or Python). Do all 5 languages for the P1 rows if time allows.

| ID | Scenario | Pass if | Pri |
|---|---|---|---|
| S7-01 | Basic send (signature, date, textbox) + CC | Emails arrive; fields sit where the DocuSign tabs were; CC gets a copy | P1 |
| S7-02 | Multiple files (PDF + DOCX) | Both files are combined; fields land on the right pages | P2 |
| S7-03 | Text tags (`{{sign\|1\|*}}`) | Fields placed at the tags; tag text hidden | P1 |
| S7-04 | Sequential signing with `enableSigningOrder` | Signer 2 is emailed only after signer 1 signs | P1 |
| S7-05 | Parallel signing | Both signers emailed at once | P2 |
| S7-06 | In-person signer, host inside the org | Host gets the session; signing completes | P1 |
| S7-07 | In-person host **outside** the org (EVAL Q2) | Record the error returned; update the reference | P1 |
| S7-08 | In-person sign link: pass the host's email, then the signer's email (SKILL.md behaviour difference 9) | Find out which works; remove the TODO from the skill | P1 |
| S7-09 | Embedded sign link called **immediately** after send (EVAL Q5) | 403 "Invalid Document ID" as documented; the skill's retry (3–5 tries, 2–3 s apart) succeeds | P1 |
| S7-10 | Embedded signing in an iframe + `redirectUrl` | Signs and redirects | P1 |
| S7-11 | `disableEmails: true` | No emails to anyone, including CC (matches the skill's warning) | P1 |
| S7-12 | Embedded sending / draft from a file, then `draftSend` | Status is `Draft`, then becomes `InProgress` | P1 |
| S7-13 | Draft from a template | Same as S7-12 | P2 |
| S7-14 | `sendViewOption`: `PreparePage` vs `FillingPage` | Record which screen each opens; confirm the mapping table | P2 |
| S7-15 | Template send with `roleIndex` looked up by name, plus `existingFormFields` prefill | Right person in each role; prefilled values shown | P1 |
| S7-16 | Formula field `[Total] - [Deposit]` (EVAL Q3) | Calculates while signing; `decimalPrecision` respected | P2 |
| S7-17 | Validation types (`EmailAddress`, `NumbersOnly`) | Bad input is rejected in the signing page | P2 |
| S7-18 | Signer auth: access code, SMS OTP | Prompted; a wrong code is rejected | P1 |
| S7-19 | Webhooks: Sent, Viewed, Signed, Completed, Declined, Revoked, Expired, SendFailed | Each arrives; signature verified; event type mapped correctly | P1 |
| S7-20 | Webhook with a bad signature or replayed (timestamp older than 300 s) | Rejected with 401 | P1 |
| S7-21 | Force a `SendFailed` (for example a field outside the page) | Handler takes the failure path | P1 |
| S7-22 | Status values from `getProperties` match the table in `rest-and-status.md` | Match | P1 |
| S7-23 | Download the signed PDF and the audit log | Signed PDF; audit log is valid | P1 |
| S7-24 | List with status, date and search filters | Correct results and paging | P2 |
| S7-25 | Remind, revoke, delete | Reminder arrives; revoked document can't be signed; deleted one is gone | P1 |
| S7-26 | Send on behalf of an approved sender identity | Sender shown as that identity; an unapproved identity gets an error | P2 |
| S7-27 | Template created through the API | `TemplateCreated` webhook arrives (async send confirmed) | P2 |
| S7-28 | Rate limit: send more than 50 requests in an hour in the sandbox | 429 with `Retry-After`; the documented header-reading code works | P2 |
| S7-29 | EU account using `eu-api.boldsign.com` | Works; the US host is refused for an EU key | P3 |
| S7-30 | Brand (`brandId`), `metaData` and labels | Applied and returned by `getProperties` | P3 |

### S8. Real-world migration (P2)

| ID | Test | Expected |
|---|---|---|
| S8-01 | Pick 1 sample per language from the DocuSign `code-examples-*` repos (send, embedded signing, template, Connect). Run the scanner, then have the skill migrate it | Migrated code compiles or runs with the stub harness; scanner effort ratings match the actual work |
| S8-02 | Run `--fail-on-found` on the migrated output | Exit code 0 (nothing left of DocuSign) |
| S8-03 | A reviewer compares behaviour with the original | No business logic changed; method names and logging style kept |

### S9. Documentation (P3)

| ID | Test | Expected |
|---|---|---|
| S9-01 | Follow the README steps (install, scan, prompts) from scratch | Works with no missing steps |
| S9-02 | Upgrade note | Accurate (see S5-09) |
| S9-03 | `gitignore.txt` and `tests/.gitignore` | Generated SDK folders (`node_modules`, `lib`, `vendor`, `bin`, `obj`) are ignored |

## 6. Open questions the tests will answer

| EVAL §8 question | Answered by |
|---|---|
| Q1 C# `DocumentSigner` argument names | S2-02 |
| Q2 In-person host outside the org | S7-07 |
| Q3 Formula field support and expressions | S2-03, S7-16 |
| Q4 Python models ignore unknown fields | SDK team decision; until then, keep the strict harness in S6 |
| Q5 Sign link right after send | S7-09 |
| Q6 `WebhookUtility` vs a manual HMAC check | S7-19 (both ways verified live) |

## 7. Exit criteria for merge

- D-1 to D-4 fixed or confirmed.
- S1: every suite PASSES on Linux; Windows is either fixed or its limits are documented.
- S2: the C# snippets compile against the latest `BoldSign.Api`.
- S5: all P1 triggering cases pass.
- S6-A: with skill, at least 22/23 assertions, steady across 3 runs; all new P1 evals pass.
- S7: all P1 live scenarios pass in C# and at least one other language; the TODOs in the skill for Q2 and Q5 are resolved.
- Every finding is logged with the template below, and the skill is updated before release.

## 8. Order of work

1. **Day 1:** fix D-1 to D-3 → S1 (run what this machine can now: scanner, Python, Node) → install .NET, JDK and PHP → finish S1.
2. **Days 2–3:** S2 (C# snippet harness), S3, S4.
3. **Days 3–4:** S5 and S6-A (re-run the evals) → write the P1 evals for S6-B.
4. **Days 5–7:** set up the sandbox → S7 in batches of 40 requests or fewer per hour (C# first, then Node or Python).
5. **Day 8:** S8 and S9 → update SKILL.md and the references from the findings → re-run S1 and S6-A as a regression check.

## 9. Results log template

| ID | Language | Date | Model | Result | Defect / note | Fixed in commit |
|---|---|---|---|---|---|---|
| S2-01 | C# | | | Pass / Fail | | |
