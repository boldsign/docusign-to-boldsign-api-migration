# Tests for the DocuSign to BoldSign migration skill

These are the tests used to check the skill before review. They check the **skill's own content**: that every BoldSign call in the references exists in the published SDKs, that the scanner finds what it should, and that the webhook guidance accepts and rejects the right requests. They make **no live BoldSign API calls**.

## Run everything

From the repository root:

```bash
bash tests/run_all.sh
```

You need Python 3.8+, Node 18+, the .NET 8 SDK, JDK 11+ with Maven, and PHP 8.1+ with Composer. The script installs the pinned SDKs itself, except for Python:

```bash
pip install -r tests/snippets/python/requirements.txt
```

If a toolchain is missing, its suite is reported as `SKIPPED`, never as passed. The script exits with code 1 if any suite fails.

**On Windows**, run the script from Git Bash. It uses the first of `python3`, `python` or `py` that really runs (Windows often has a `python3` that is only a Microsoft Store stub), and it uses the right Java classpath separator for the OS. To use a particular interpreter, such as a virtual environment with `boldsign` installed, set `PYTHON`:

```bash
PYTHON=.venv/Scripts/python.exe bash tests/run_all.sh
```

PHP on Windows needs the `curl`, `fileinfo`, `mbstring`, `openssl` and `zip` extensions turned on in `php.ini` for Composer to work.

## SDK versions tested

| Language | Package | Version |
|---|---|---|
| Python | `boldsign` (PyPI) | 4.0.0 |
| Node.js | `boldsign` (npm) | 4.0.0 |
| Java | `com.boldsign:boldsign-java` (Maven) | 8.0.0 |
| PHP | `boldsign/boldsign-php` (Composer) | 4.0.0 |
| C# | `BoldSign.Api` (NuGet) | 7.4.0 |

## Test cases

### 1. Scanner (`tests/scanner/test_scan_docusign.py`, 19 tests)

Runs `BoldSign/scripts/scan_docusign.py` on `evals/fixtures` and on small inline samples.

| Test | What it checks |
|---|---|
| `test_total_findings` | The fixtures produce exactly 116 findings |
| `test_effort_split` | 60 direct, 51 change, 5 manual |
| `test_all_five_languages` | C#, Java, Node.js, PHP and Python are all detected |
| `test_all_five_manifests` | `App.csproj`, `pom.xml`, `package.json`, `composer.json` and `requirements.txt` are flagged for an SDK swap |
| `test_manual_items` | Witness, composite templates, formula tabs and approve tabs are marked manual |
| `test_every_finding_points_to_a_reference` | Every finding names a reference file that exists |
| `test_no_false_positives_in_clean` | Nothing in `fixtures/clean/` is flagged |
| `test_clean_folder_has_no_findings` | Scanning `clean/` alone gives 0 findings |
| `test_boldsign_code_is_not_flagged` | BoldSign SDK code is not reported as a DocuSign package |
| `test_fail_on_found_with_docusign` | `--fail-on-found` exits 1 when DocuSign code remains |
| `test_fail_on_found_when_clean` | `--fail-on-found` exits 0 on clean code |
| `test_markdown_output` | The default Markdown report runs and shows the total |
| `test_java_setters` | Java setters such as `setRoutingOrder` are matched |
| `test_php_connect_header` | PHP `$_SERVER['HTTP_X_DOCUSIGN_SIGNATURE_1']` is matched as a webhook finding |
| `test_csharp_dll_reference` | A csproj `Reference Include="DocuSign.eSign.dll"` is detected as a package |
| `test_other_docusign_apis_marked_out_of_scope` | DocuSign Admin API usage is reported (out of scope for this skill) |
| `test_connect_hmac_validation_flagged` | DocuSign Connect HMAC validation code (base64 HMAC-SHA256 in a file that mentions DocuSign) is flagged in Node.js, C#, Java and PHP, with a pointer to `references/webhooks.md` |
| `test_hmac_without_docusign_not_flagged` | HMAC code in a file that never mentions DocuSign is not flagged |
| `test_unrelated_code_not_flagged` | Generic names like `Signer`, `accountId` and `get_document` in non-DocuSign code are ignored |

`test_every_finding_points_to_a_reference` found a real bug while this suite was being written: webhook findings pointed to `webhooks.md` instead of `references/webhooks.md`. The scanner was fixed in this pull request.

### 2. Reference snippets against the real SDKs

Each check extracts every code block marked `BoldSign` from one reference file and verifies it against the real SDK.

| Suite | File checked | How | What fails it |
|---|---|---|---|
| `snippets/python/check_snippets.py` | `python.md` (10 blocks) | Runs each block. API calls are replaced by stubs bound to the real method signatures | A method that does not exist, wrong arguments, or **an unknown model field**. The SDK normally ignores unknown fields silently, so the check patches models to reject them |
| `snippets/node/` (`npm run check`) | `nodejs.md` (10 blocks) | `tsc --strict` against the SDK's type definitions | A wrong method, class, property or type |
| `snippets/java/` | `java.md` (10 blocks) | `javac` against the SDK jars | A wrong method, class or argument type |
| `snippets/csharp/` | `csharp.md` (16 blocks) | `dotnet build` against the `BoldSign.Api` package. Each block becomes its own method; DocuSign "before" blocks are skipped | A wrong method, class, constructor, property or type |
| `snippets/php/` | `php.md` (10 blocks) | Runs each block. Each API call is checked by reflection against the real method | A method that does not exist, or the wrong number of arguments |

**Do the checks catch mistakes?** Before committing, `createEmbeddedRequestUrlTemplate` was misspelled in all four references. All four checks failed (exit codes: Python 1, Node 2, Java 1, PHP 255). The files were then restored.

### 3. Webhook signature checks

Every language is tested against the scheme in `references/webhooks.md`: `HMAC-SHA256(secret, t + "." + rawBody)`, with a 300 second tolerance.

| Case | Expected | Python | Java | PHP | Node.js | C# |
|---|---|---|---|---|---|---|
| Valid signature | accept | ✅ | ✅ | ✅ | ✅ (200) | ✅ (200) |
| Valid signature in `s1` (secret rotation) | accept | ✅ | | ✅ | ✅ (200) | ✅ (200) |
| Wrong secret | reject | ✅ | ✅ | ✅ | ✅ (401) | ✅ (401) |
| HMAC of the body without the timestamp | reject | ✅ | ✅ | ✅ | ✅ (401) | ✅ (401) |
| Body changed after signing | reject | ✅ | | ✅ | |  |
| Signature older than 300 s | reject | ✅ | ✅ | ✅ | ✅ (401) | ✅ (401) |
| Missing header | reject | | | | ✅ (401) | ✅ (401) |
| `parseEvent` reads `eventType` | `Completed` | ✅ | ✅ | ✅ | |  |

Where each language is tested:
- **Python, Java, PHP:** the SDK's `WebhookUtility`, which the skill now requires in those languages. Tests are in `webhooks/test_webhook_python.py`, `snippets/java/WebhookTest.java` and `webhooks/test_webhook_php.php`.
- **C#:** there is no SDK helper either. `snippets/csharp/WebhookTest.cs` calls the ASP.NET Core action from `webhooks.md`, unchanged, with signed requests.
- **Node.js:** there is no SDK helper, so the test runs the Express handler from `webhooks.md` as written and sends it real HTTP requests (`snippets/node/test_webhook.js`). This test showed that the snippet used `app` without creating it. `const app = express();` was added to `webhooks.md`.

### 4. Evals (agent behaviour)

`evals/evals.json` has six prompts with assertions. On 14 Dec 2026 each prompt was run by an agent with the skill and by one without it, and the output code was run against the real SDKs using the scripts in `evals/harness/`.

Full results: `evals/results/2026-12-14/EVAL-REPORT.md`.

| | With skill | Without skill |
|---|---|---|
| Assertions passed | 21 / 23 | 17 / 23 |
| Migrated code that ran against the real SDK (evals 1, 2) | 2 / 2 | 0 / 2 |

The four skill fixes the evals pointed to are included in this pull request. The evals were **not re-run** after those fixes.

## Results on 14 Dec 2026 (IST)

| Suite | Result |
|---|---|
| Scanner tests (19) | PASS |
| Python snippets, 9 blocks | PASS |
| Python webhook, 7 tests | PASS |
| Node snippets (`tsc --strict`) and webhook handler, 6 cases | PASS |
| Java snippets (`javac`) and webhook, 5 checks | PASS |
| PHP snippets, 9 blocks | PASS |
| PHP webhook, 7 checks | PASS |

## Results on 15 Dec 2026 (IST), Windows 11

Run with `bash tests/run_all.sh` from Git Bash, using Python 3.12, Node 26, OpenJDK 21 with Maven 3.9.16, and PHP 8.4 with Composer 2.11.

| Suite | Result |
|---|---|
| Scanner tests (19) | PASS |
| Python snippets, 10 blocks | PASS |
| Python webhook, 7 tests | PASS |
| Node snippets (`tsc --strict`, 10 blocks) and webhook handler, 6 cases | PASS |
| Java snippets (`javac`, 10 blocks) and webhook, 5 checks | PASS |
| PHP snippets, 10 blocks | PASS |
| PHP webhook, 7 checks | PASS |
| C# snippets (`dotnet build`, 16 blocks, `BoldSign.Api` 7.4.0) and webhook handler, 6 cases | PASS (after the fixes below) |

Before this run, the scanner reported Windows paths with `\` (now always `/`), and `run_all.sh` failed on Windows because of `python3` and the Java classpath separator. All three are fixed.

On PHP 8.4, `boldsign/boldsign-php` 4.0.0 prints deprecation warnings (`WebhookEvent::__construct()` and `WebhookEventMetadata::__construct()`: implicitly nullable `$data`). The tests still pass. This is an SDK issue to raise with the SDK team.

**C# first compile (15 Dec).** Compiling `csharp.md` against `BoldSign.Api` 7.4.0 for the first time gave 11 errors in the reference, all now fixed:

- `FormField` has no parameterless constructor and no `FieldType` property (it is `Type`). Every field is now built with named constructor arguments (`id:`, `type:`, `pageNumber:`, `bounds:`, `isRequired:`).
- `EmbeddedDocumentRequest.RedirectUrl` and `EmbeddedSendCreated.SendUrl` are `Uri`, not `string`.
- `DownloadDocument` and `DownloadAuditLog` return a `Stream`, not `byte[]`.
- `SenderIdentityRequest` takes `name`, `email` and `notificationSettings` in its constructor. The C# SDK has no `RerequestSenderIdentity`.
- In C# the draft send call is `DocumentClient.SendDocumentFromDraft(documentId)`, not `DraftSend`. Template embedded send is `TemplateClient.CreateEmbeddedRequestUrl(EmbeddedTemplateRequest)`.
- Enum spellings in the tab table: `FieldType.CheckBox`, `FieldType.Drawing`, `FieldType.Company`, `FieldType.Title`.

`DocumentSigner` accepts both `(name:, emailAddress:)` and `(signerName:, signerEmail:)`: the SDK has both constructors.

**Do the checks catch mistakes?** Misspelling `GetEmbeddedSignLink` in `csharp.md` makes the C# build fail (exit 1), then it passes again once restored.

## Also run, not automated here

- **Scanner on DocuSign's public code-example repos** (`code-examples-csharp`, `-java`, `-node`, `-php`, `-python`): 1,206 to 2,308 findings per repo, about 2 s each. A hand spot check of 15 manual findings showed all were true positives. The Connect HMAC rule found 7 Connect validation files across these repos, with no false positives.
- **Scanner on 30 real DocuSign samples** (6 scenarios in 5 languages, copied from the repos above): 589 findings, all 5 languages and package files detected. This run showed the scanner missed DocuSign Connect HMAC validation code, and the `connect-hmac-compute` rule was added. The Python Connect sample never mentions DocuSign, so it still cannot be identified from that file alone.
- **Scanner on the BoldSign SDK repos:** 0 findings.

These repos are large and are not copied into this one. To repeat the check, clone them and run the scanner on each.

## Not covered

- **Live API behaviour:** nothing here calls the BoldSign API. Status values, validation errors and async timing come from the SDK source.
