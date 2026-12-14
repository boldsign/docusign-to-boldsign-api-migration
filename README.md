# DocuSign to BoldSign API Migration Skill

An AI agent skill that converts existing DocuSign eSignature integrations to BoldSign, in **C# / .NET, Node.js / TypeScript, Python, Java and PHP**. It includes a codebase scanner that finds every DocuSign SDK usage and maps it to the BoldSign equivalent.

## Overview

This repository is an **AI agent skill**: a set of instructions and reference files that an AI coding assistant, such as Claude Code, loads when a developer asks for help. It teaches the assistant how to move code built on the DocuSign eSignature API to the BoldSign API.

### What it does

1. **Finds the DocuSign code.** A scanner script reads a codebase and lists every DocuSign call, file by file. Each finding comes with:
   - the BoldSign equivalent
   - an effort level: a direct swap, a change in shape or behaviour, or manual work
2. **Rewrites the code.** The assistant follows side-by-side DocuSign and BoldSign examples in C#, Node.js, Python, Java and PHP. It keeps the application's structure and replaces only the eSignature layer, covering:
   - sending, templates and recipients
   - embedded signing and embedded sending
   - drafts, status and downloads
   - webhooks
3. **Flags what does not map one to one.** It marks these with a `TODO(boldsign-migration)` comment, so nothing is dropped silently:
   - DocuSign features with no direct BoldSign equivalent, such as witnesses or approve tabs
   - behaviour differences, such as asynchronous sending and email settings

The scanner also works on its own. Use it to size a migration before you start, or in CI to confirm that no DocuSign code remains.

### Who it is for

| Who | How it helps |
|---|---|
| **Developers moving from DocuSign to BoldSign** | Ask your AI assistant to migrate your code. It uses real BoldSign SDK methods, checked against the published SDKs, instead of guessing. |
| **Teams evaluating BoldSign** | Run the scanner to see how much code would change and which parts need manual work, before committing to a switch. |
| **Solutions engineers and partners** | Scan a sample codebase and show the effort breakdown and the migrated code during a technical review. |
| **Teams maintaining a BoldSign integration** | Use the references as one tested source of DocuSign to BoldSign mappings, and run the scanner in CI after the migration. |

### What it does not do

- **It is not a push-button converter.** The AI assistant writes the new code, but a developer still needs to review the changes, decide on each `TODO(boldsign-migration)` item and test every flow in a BoldSign sandbox before going live.
- **It does not move data.** Existing DocuSign templates, documents and completed records are not copied to BoldSign. Recreate templates in BoldSign first, then update the template IDs and role indexes in the code.
- **It covers DocuSign eSignature API code only.** Other DocuSign APIs (Admin, Click, Rooms, Monitor, WebForms, Maestro, Navigator) are out of scope. The scanner reports them so they are not missed.

## How it works

A skill does not run on its own. It gives the AI assistant knowledge and tools it would not otherwise have, and the assistant uses them while it works in the developer's codebase.

| What the skill provides | File | How the assistant uses it |
|---|---|---|
| **A trigger description** | `BoldSign/SKILL.md` (frontmatter) | The assistant reads only this short description at first. When a request mentions migrating from DocuSign, or pastes DocuSign SDK code, it loads the rest of the skill. |
| **A step-by-step workflow** | `BoldSign/SKILL.md` | Scan, load the reference for the project's language, migrate in a fixed order (setup, send, recipients, templates, embedded flows, lifecycle, webhooks, configuration), then hand over a summary. |
| **Concept and field maps** | `BoldSign/SKILL.md` | Tables that map DocuSign concepts to BoldSign: envelope to document, tabs to form fields, `roleName` to `roleIndex`, `void` to `revoke`, statuses and events. |
| **Behaviour differences and rules** | `BoldSign/SKILL.md` | Points the assistant must raise with the developer, such as asynchronous sending and `disableEmails` applying to every recipient. Rules it must follow: never invent a method, never hardcode keys, always verify webhook signatures, mark gaps with a TODO. |
| **Side-by-side code per language** | `BoldSign/references/*.md` | DocuSign code next to the BoldSign equivalent for each task, in C#, Node.js, Python, Java and PHP. The assistant reads only the file for the project's language, plus `webhooks.md` and `rest-and-status.md` when needed. |
| **A codebase scanner** | `BoldSign/scripts/scan_docusign.py` | The assistant runs it first to list every DocuSign call, with the BoldSign equivalent, an effort level and the reference section to read. This keeps the migration complete on large codebases. |

Why it is built this way:
- **Short at the start.** The assistant loads only what the task needs: the description first, then the workflow, then a single language file. Large codebases leave room for the actual code.
- **Grounded in the real SDKs.** The assistant copies patterns from examples that are checked against the published SDKs, instead of recalling method names from memory. Without the skill, assistants in our evals called methods that do not exist.
- **Complete.** The scanner finds every DocuSign call, so nothing is missed by reading files one at a time.

## What is in this repository

```text
docusign-to-boldsign-api-migration/
├── README.md
├── LICENSE.txt
├── gitignore.txt
├── BoldSign/
│   ├── SKILL.md                     # workflow, concept and tab mapping, rules (all languages)
│   ├── references/
│   │   ├── csharp.md                # C# / .NET side-by-side code
│   │   ├── nodejs.md                # Node.js / TypeScript side-by-side code
│   │   ├── python.md                # Python side-by-side code
│   │   ├── java.md                  # Java side-by-side code
│   │   ├── php.md                   # PHP side-by-side code
│   │   ├── webhooks.md              # Connect to BoldSign webhooks, signature check per language
│   │   └── rest-and-status.md       # REST endpoints, statuses, rate limits, checklist
│   └── scripts/
│       └── scan_docusign.py         # codebase scanner (Python 3.8+, no dependencies)
├── evals/
│   ├── evals.json                   # test prompts for the skill, with assertions
│   ├── fixtures/                    # small DocuSign samples in each language
│   ├── harness/                     # runs migrated Node and Python code against the real SDK
│   └── results/2026-12-14/          # eval report and every agent output (with and without the skill)
└── tests/
    ├── README.md                    # every test case and the latest results
    ├── run_all.sh                   # runs all suites
    ├── scanner/                     # unit tests for scan_docusign.py
    ├── snippets/                    # checks reference code against the Python, Node, Java and PHP SDKs
    └── webhooks/                    # signature verification tests
```

## Testing

Run `bash tests/run_all.sh` from the repository root. It checks the scanner, compiles or runs every Node.js, Python, Java and PHP snippet in `BoldSign/references` against the published SDKs, and tests webhook signature verification in each language. See `tests/README.md` for the test cases and `evals/results/2026-12-14/EVAL-REPORT.md` for the eval results.

## What the skill covers

- Client setup: DocuSign JWT / OAuth and `accountId` to BoldSign API key or OAuth
- Envelopes to documents, documents (base64) to file uploads
- Recipients: signers, CC, **in-person signers** (with host), certified delivery, routing order
- Tabs to form fields, including anchor strings to text tags
- Templates: **`TemplateRole`** (`roleName`) to `Role` (`roleIndex`), with a role lookup helper and tab prefill
- Embedded signing: **`RecipientViewRequest`** / `createRecipientView` to `getEmbeddedSignLink`
- Embedded sending and drafts: `createSenderView` and `status: created` to embedded requests and `draftSend`
- Status, download, audit trail, list, remind, void, delete
- Webhooks: Connect and `eventNotification` to BoldSign webhooks, with HMAC signature verification
- Sending on behalf of other users: JWT impersonation to sender identities

## Install

1. Download or clone this repository.
2. Copy the `BoldSign/` folder into your agent's skills folder (for Claude Code: `~/.claude/skills/` or `.claude/skills/` in your project).
3. Ask the agent to migrate your DocuSign code, or point it at your repository.

## Upgrading from the .NET-only version

Earlier versions of this skill covered C# / .NET only and were named `docusign-to-boldsign-migration-dotnet`. The skill is now named **`docusign-to-boldsign-migration`** and covers C#, Node.js, Python, Java and PHP.

- **Replace the old folder, do not add a second one.** Delete the `BoldSign/` folder you copied before, then copy the new one in its place. With both installed, the agent sees two overlapping skills and may pick the old one.
- **Update anything that calls the skill by name.** If you type `/docusign-to-boldsign-migration-dotnet`, or name the skill in your own instructions, scripts or prompt templates, change it to `docusign-to-boldsign-migration`.
- **Nothing else changes for .NET users.** The agent still picks the skill automatically for DocuSign migration requests. The C# guidance now lives in `BoldSign/references/csharp.md`, with fixes for drafts, KBA, in-person signers and webhook events.
- **Existing installs keep working until you upgrade.** Your copied folder does not change when this repository is updated.

## Scan a codebase

```bash
python3 BoldSign/scripts/scan_docusign.py path/to/your/repo --format markdown > docusign-scan.md
```

The report lists the DocuSign packages to replace, the languages found and every DocuSign construct with file, line, the BoldSign equivalent, an effort rating (`direct`, `change`, `manual`) and the reference section to read. Use `--format json` for tooling, and `--fail-on-found` in CI to confirm nothing is left after the migration.

## Example prompts

- `Migrate this Node.js DocuSign integration to BoldSign.`
- `Scan this repo for DocuSign usage and plan the BoldSign migration.`
- `Convert our Python embedded signing flow (createRecipientView) to BoldSign.`
- `What is the BoldSign equivalent of TemplateRole with roleName in Java?`
- `Rewrite this PHP in-person signing code for BoldSign.`
- `Replace our DocuSign Connect webhook handler in C# with a BoldSign webhook.`

## Notes

- Generated code should be reviewed and tested end to end in a BoldSign sandbox before going live.
- BoldSign sends documents asynchronously: handle the `SendFailed` webhook.
- Use webhooks instead of polling for status.

## Related resources

- BoldSign API documentation: https://developers.boldsign.com
- BoldSign SDKs: [Node.js](https://github.com/boldsign/boldsign-node-sdk), [Python](https://github.com/boldsign/boldsign-python-sdk), [Java](https://github.com/boldsign/boldsign-java-sdk), [PHP](https://github.com/boldsign/boldsign-php-sdk), [.NET (NuGet)](https://www.nuget.org/packages/BoldSign.Api)
- BoldSign website: https://boldsign.com

## License

This project is licensed under the MIT License. See `LICENSE.txt`.
