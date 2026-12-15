#!/usr/bin/env python3
"""Scan a codebase for DocuSign eSignature SDK and REST usage and map each hit to BoldSign.

Covers C# / .NET, Node.js / TypeScript, Python, Java and PHP, plus dependency
manifests and configuration files. Standard library only (Python 3.8+).

Usage:
    python3 scan_docusign.py <path> [--format markdown|json] [--exclude DIR ...] [--fail-on-found]

Effort ratings:
    direct  rename or one-to-one swap
    change  same capability, different shape or behaviour (read the reference section)
    manual  no direct BoldSign equivalent; needs a decision
"""

import argparse
import json
import os
import re
import sys
from collections import Counter, OrderedDict

SOURCE_EXT = {
    ".cs": "C#", ".vb": "VB.NET",
    ".js": "Node.js", ".mjs": "Node.js", ".cjs": "Node.js", ".ts": "Node.js", ".tsx": "Node.js", ".jsx": "Node.js",
    ".py": "Python",
    ".java": "Java", ".kt": "Kotlin",
    ".php": "PHP",
}
CONFIG_EXT = {".json", ".yml", ".yaml", ".env", ".config", ".properties", ".xml", ".ini", ".toml"}
CONFIG_NAMES = {".env", ".env.example", ".env.local", ".env.sample"}
MANIFESTS = {
    "package.json": ("Node.js", r'"docusign-esign"\s*:'),
    "requirements.txt": ("Python", r"(?im)^\s*docusign[-_]esign\b"),
    "pyproject.toml": ("Python", r"docusign[-_]esign"),
    "Pipfile": ("Python", r"docusign[-_]esign"),
    "setup.py": ("Python", r"docusign[-_]esign"),
    "setup.cfg": ("Python", r"docusign[-_]esign"),
    "pom.xml": ("Java", r"<artifactId>\s*docusign-esign-java\s*</artifactId>"),
    "build.gradle": ("Java", r"docusign-esign-java"),
    "build.gradle.kts": ("Java", r"docusign-esign-java"),
    "composer.json": ("PHP", r'"docusign/esign-client"\s*:'),
    "packages.config": ("C#", r'id="DocuSign\.eSign"'),
}
BOLDSIGN_PACKAGE = {
    "C#": "BoldSign.Api (NuGet)",
    "Node.js": "boldsign (npm)",
    "Python": "boldsign (PyPI)",
    "Java": "com.boldsign:boldsign-java (Maven)",
    "PHP": "boldsign/boldsign-php (Composer)",
}
REFERENCE = {
    "C#": "references/csharp.md", "VB.NET": "references/csharp.md",
    "Node.js": "references/nodejs.md", "Python": "references/python.md",
    "Java": "references/java.md", "Kotlin": "references/java.md", "PHP": "references/php.md",
}
SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "vendor", "bin", "obj", "target", "dist", "build", "out",
    ".venv", "venv", "env", "__pycache__", ".tox", ".idea", ".vs", ".gradle", "packages", "coverage",
}
MAX_FILE_BYTES = 2 * 1024 * 1024

# A file counts as DocuSign code when it matches one of these. Context-gated rules only fire in such files.
# DocuSign Connect HMAC: a base64 HMAC-SHA256 of the body alone. Flagged in source files that
# mention DocuSign, because BoldSign signs "timestamp.body" as hex and sends a different header.
CONNECT_HMAC = re.compile(r"createHmac\(\s*['\"]sha256['\"]|\bHMACSHA256\b|\bHmacSHA256\b"
                          r"|\bhash_hmac\(|\bhmac\.new\(")

DOCUSIGN_MARKER = re.compile(
    r"docusign[-_]esign|com\.docusign\.esign|DocuSign\\eSign|DocuSign\.eSign|require\(['\"]docusign"
    r"|from ['\"]docusign|\bEnvelopesApi\b|docusign\.net|account-d\.docusign\.com|account\.docusign\.com",
    re.IGNORECASE,
)


OTHER_API = re.compile(r"DocuSign[.\\\\](?:Admin|Click|Rooms|Monitor|WebForms|Maestro|Navigator)\b|docusign-(?:admin|click|rooms|monitor|webforms|maestro|navigator)\b|com\.docusign\.(?:admin|click|rooms|monitor|webforms)\b")


def names(*base):
    """camelCase, snake_case and PascalCase variants of identifiers, as one alternation."""
    out = []
    for b in base:
        snake = re.sub(r"(?<!^)(?=[A-Z])", "_", b).lower()
        out += [b, snake, b[0].upper() + b[1:]]
    return "|".join(sorted(set(out), key=len, reverse=True))


def rule(rid, pattern, category, boldsign, effort, section, gated=True):
    return {"id": rid, "re": re.compile(pattern), "category": category, "boldsign": boldsign,
            "effort": effort, "section": section, "gated": gated}


TAB_MAP = [
    ("signHereTabs", "SignHere", "FormField fieldType Signature", "direct"),
    ("initialHereTabs", "InitialHere", "FormField fieldType Initial", "direct"),
    ("dateSignedTabs", "DateSigned", "FormField fieldType DateSigned", "direct"),
    ("textTabs", None, "FormField fieldType TextBox (tabLabel to id)", "direct"),
    ("checkboxTabs", None, "FormField fieldType CheckBox", "direct"),
    ("radioGroupTabs", "RadioGroup", "FormField fieldType RadioButton, one per option with groupName", "change"),
    ("listTabs", None, "FormField fieldType Dropdown", "direct"),
    ("noteTabs", None, "FormField fieldType Label", "direct"),
    ("signerAttachmentTabs", "SignerAttachment", "FormField fieldType Attachment", "direct"),
    ("emailTabs", None, "FormField TextBox with validationType EmailAddress", "change"),
    ("numberTabs", None, "FormField TextBox with validationType NumbersOnly", "change"),
    ("numericalTabs", None, "FormField TextBox with validationType NumbersOnly", "change"),
    ("dateTabs", None, "FormField fieldType EditableDate", "direct"),
    ("fullNameTabs", None, "FormField Label prefilled with the signer name", "change"),
    ("companyTabs", None, "FormField fieldType Company", "direct"),
    ("titleTabs", None, "FormField fieldType Title", "direct"),
    ("drawTabs", None, "FormField fieldType Drawing", "direct"),
    ("envelopeIdTabs", None, "FormField Label, or hideDocumentId false", "change"),
    ("formulaTabs", "FormulaTab", "FormField fieldType Formula; rewrite the expression", "manual"),
    ("approveTabs", None, "No equivalent; handle in app logic", "manual"),
    ("declineTabs", None, "Built in: signers can decline by default; remove", "direct"),
    ("smartSectionTabs", None, "No equivalent", "manual"),
    ("notarizeTabs", None, "No equivalent", "manual"),
]

RULES = [
    # Setup
    rule("import", r"docusign[-_]esign|com\.docusign\.esign|DocuSign\\eSign|using\s+DocuSign\.eSign",
         "Setup", "Import the BoldSign SDK", "direct", "1. Client setup", gated=False),
    rule("base-url", r"demo\.docusign\.net|[a-z0-9]+\.docusign\.net/restapi|account(?:-d)?\.docusign\.com",
         "Setup", "https://api.boldsign.com (US) or https://eu-api.boldsign.com (EU)", "direct", "1. Client setup", gated=False),
    rule("jwt", r"\b(?:" + names("requestJWTUserToken", "requestJWTApplicationToken") + r"|request_jwt_user_token|request_jwt_application_token)\b",
         "Setup", "API key (server-to-server) or BoldSign OAuth; delete token code", "change", "1. Client setup"),
    rule("oauth-code", r"\b(?:generateAccessToken|generate_access_token|GenerateAccessToken|getOAuthBasePath|setOAuthBasePath|set_oauth_host_name|SetOAuthBasePath)\b",
         "Setup", "BoldSign OAuth or API key; delete DocuSign OAuth code", "change", "1. Client setup"),
    rule("user-info", r"\b(?:getUserInfo|get_user_info|GetUserInfo)\b",
         "Setup", "Remove: no account or base-path lookup in BoldSign", "direct", "1. Client setup"),
    rule("account-id", r"\b(?:accountId|account_id|AccountId|ACCOUNT_ID)\b|\$accountId\b",
         "Setup", "Remove: BoldSign takes the account from the API key", "direct", "1. Client setup"),
    rule("other-docusign-api", r"\bDocuSign\.(?:Admin|Click|Rooms|Monitor|WebForms|Maestro|Navigator)\b|docusign-(?:admin|click|rooms|monitor|webforms|maestro|navigator)\b|com\.docusign\.(?:admin|click|rooms|monitor|webforms)\b|DocuSign\\(?:Admin|Click|Rooms|Monitor|WebForms)\b",
         "Out of scope", "Not the eSignature API: no BoldSign mapping in this skill; review separately", "manual", "SKILL.md", gated=False),
    rule("env-config", r"\bDOCUSIGN_[A-Z0-9_]+\b|\"DocuSign\"\s*:",
         "Setup", "BOLDSIGN_API_KEY, BOLDSIGN_WEBHOOK_SECRET, BOLDSIGN_BASE_URL", "direct", "10. Configuration", gated=False),

    # Send
    rule("envelopes-api", r"\bEnvelopesApi\b", "Send", "DocumentApi (C#: DocumentClient)", "direct", "2. Send an envelope", gated=False),
    rule("templates-api", r"\bTemplatesApi\b", "Templates", "TemplateApi (C#: TemplateClient)", "direct", "4. Templates"),
    rule("create-envelope", r"\b(?:createEnvelope|create_envelope|CreateEnvelope)\b",
         "Send", "sendDocument, or sendUsingTemplate when templateId is set; async: handle SendFailed", "change", "2. Send an envelope"),
    rule("envelope-definition", r"\bEnvelopeDefinition\b", "Send", "SendForSign (or SendForSignFromTemplateForm)", "change", "2. Send an envelope"),
    rule("document-base64", r"\b(?:documentBase64|document_base64|DocumentBase64)\b|'document_base64'",
         "Send", "files (stream or path) or fileUrls; multipart, not base64", "change", "2. Send an envelope"),
    rule("draft-status", r"""(?i)status['"]?\s*(?:=>|=|:)\s*['"]created['"]|setStatus\(\s*["']created["']\s*\)""",
         "Send", "createEmbeddedRequestUrlDocument (file) or createEmbeddedRequestUrlTemplate (template) to save a draft, then draftSend", "change", "6. Embedded sending and drafts"),
    rule("email-subject", r"\b(?:emailSubject|email_subject|EmailSubject)\b", "Send", "title", "direct", "2. Send an envelope"),
    rule("email-blurb", r"\b(?:emailBlurb|email_blurb|EmailBlurb)\b", "Send", "message", "direct", "2. Send an envelope"),
    rule("custom-fields", r"\b(?:customFields|custom_fields|CustomFields|TextCustomField|ListCustomField)\b",
         "Send", "metaData (key-value) or labels", "change", "2. Send an envelope"),
    rule("bulk-send", r"\b(?:BulkEnvelopesApi|BulkSendingList|bulkSendingList|bulk_sending_list|createBulkSendList|create_bulk_send_list)\b",
         "Send", "No one-to-one bulk list API in the SDK reference; loop sendUsingTemplate or confirm bulk options with BoldSign", "manual", "2. Send an envelope"),

    # Recipients
    rule("signer", r"(?<![A-Za-z_.])(?:docusign\.)?Signer(?:\.constructFromObject|\s*\(|\s*\{)|new\s+(?:docusign\.)?(?:\\?DocuSign\\eSign\\Model\\)?Signer\b",
         "Recipients", "DocumentSigner with signerType Signer; tabs move to formFields", "change", "2. Send an envelope"),
    rule("carbon-copy", r"\bCarbonCopy\b|\b(?:carbonCopies|carbon_copies|CarbonCopies)\b",
         "Recipients", "cc list of DocumentCC (email only)", "direct", "2. Send an envelope"),
    rule("in-person", r"\bInPersonSigner\b|\b(?:inPersonSigners|in_person_signers|InPersonSigners)\b",
         "Recipients", "DocumentSigner signerType InPersonSigner + hostEmail (host must be in your BoldSign org)", "change", "3. Recipients"),
    rule("certified-delivery", r"\bCertifiedDelivery\b|\b(?:certifiedDeliveries|certified_deliveries)\b",
         "Recipients", "signerType Reviewer", "change", "3. Recipients"),
    rule("unsupported-recipient", r"(?<![A-Za-z_])(?:docusign\.)?(?:Editor|Agent|Intermediary|Witness)(?:\.constructFromObject|\s*\(\s*(?:\[|\{|[a-z_]+=))|new\s+(?:docusign\.)?(?:Editor|Agent|Intermediary|Witness)\b|\b(?:intermediaries|witnesses)\b",
         "Recipients", "No equivalent recipient type; redesign the flow", "manual", "3. Recipients"),
    rule("routing-order", r"\b(?:routingOrder|routing_order|RoutingOrder)\b|'routing_order'",
         "Recipients", "signerOrder + enableSigningOrder true on the send", "change", "3. Recipients"),
    rule("client-user-id", r"\b(?:clientUserId|client_user_id|ClientUserId)\b|'client_user_id'",
         "Embedded", "Remove; call getEmbeddedSignLink after send; set disableEmails if signers must not get email", "change", "5. Embedded signing"),
    rule("access-code", r"\b(?:accessCode|access_code|AccessCode)\b", "Recipients",
         "authenticationType AccessCode + authenticationCode", "direct", "3. Recipients"),
    rule("phone-auth", r"\b(?:phoneAuthentication|phone_authentication|PhoneAuthentication|smsAuthentication|sms_authentication|SmsAuthentication)\b",
         "Recipients", "authenticationType SMSOTP + phoneNumber", "change", "3. Recipients"),
    rule("id-verification", r"\b(?:identityVerification|identity_verification|IdentityVerification|idCheckConfigurationName|id_check_configuration_name)\b",
         "Recipients", "authenticationType IdVerification (KBA is also available)", "change", "3. Recipients"),

    # Tabs
    rule("tabs", r"\b(?:Tabs\.constructFromObject|new\s+(?:docusign\.)?Tabs\b)|(?<![A-Za-z_.])Tabs\s*\(",
         "Tabs", "formFields list on the signer", "change", "2. Send an envelope"),
    rule("position", r"\b(?:xPosition|x_position|XPosition|yPosition|y_position|YPosition)\b|'x_position'|'y_position'",
         "Tabs", "bounds Rectangle(x, y, width, height) as numbers", "change", "2. Send an envelope"),
    rule("anchor", r"\b(?:anchorString|anchor_string|AnchorString)\b|'anchor_string'",
         "Tabs", "Text tags in the file with useTextTags true, or fixed coordinates", "change", "2. Send an envelope"),
    rule("tab-label", r"\b(?:tabLabel|tab_label|TabLabel)\b|'tab_label'", "Tabs", "FormField id", "direct", "2. Send an envelope"),
]

for key, cls, target, effort in TAB_MAP:
    pat = r"\b(?:" + names(key) + r")\b|'" + re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower() + "'"
    if cls:
        pat += r"|(?<![A-Za-z_])" + cls + r"(?:\.constructFromObject|\s*\(|\s*\{)|new\s+(?:docusign\.)?" + cls + r"\b"
    RULES.append(rule("tab-" + key, pat, "Tabs", target, effort, "Tabs to form fields (SKILL.md)"))

RULES += [
    # Templates
    rule("template-role", r"\bTemplateRole\b", "Templates", "Role with roleIndex (look up the index from template properties)", "change", "4. Templates"),
    rule("template-roles", r"\b(?:templateRoles|template_roles|TemplateRoles)\b|'template_roles'", "Templates", "roles on SendForSignFromTemplateForm", "change", "4. Templates"),
    rule("role-name", r"\b(?:roleName|role_name|RoleName)\b|'role_name'", "Templates", "roleIndex (1 to 50)", "change", "4. Templates"),
    rule("composite-templates", r"\b(?:compositeTemplates|composite_templates|CompositeTemplates|CompositeTemplate|ServerTemplate|InlineTemplate)\b",
         "Templates", "Send using multiple templates or template mergeAndSend", "manual", "4. Templates"),

    # Embedded
    rule("recipient-view-request", r"\bRecipientViewRequest\b", "Embedded",
         "getEmbeddedSignLink(documentId, signerEmail, countryCode, phoneNumber, signLinkValidTill, redirectUrl)", "change", "5. Embedded signing"),
    rule("create-recipient-view", r"\b(?:createRecipientView|create_recipient_view|CreateRecipientView)\b", "Embedded",
         "getEmbeddedSignLink; returns signLink", "change", "5. Embedded signing"),
    rule("return-url", r"\b(?:returnUrl|return_url|ReturnUrl)\b|'return_url'", "Embedded", "redirectUrl", "direct", "5. Embedded signing"),
    rule("frame-ancestors", r"\b(?:frameAncestors|frame_ancestors|FrameAncestors|messageOrigins|message_origins|MessageOrigins|pingUrl|ping_url|PingUrl)\b",
         "Embedded", "Remove: no equivalent setting", "direct", "5. Embedded signing"),
    rule("sender-view", r"\b(?:createSenderView|create_sender_view|CreateSenderView|ReturnUrlRequest|EnvelopeViewRequest)\b", "Embedded",
         "createEmbeddedRequestUrlDocument; returns sendUrl", "change", "6. Embedded sending and drafts"),
    rule("other-views", r"\b(?:createConsoleView|create_console_view|CreateConsoleView|createCorrectView|create_correct_view|CreateCorrectView|createEditView|create_edit_view|CreateEditView)\b",
         "Embedded", "No direct match; consider createEmbeddedEditUrl (edit) or the BoldSign web app", "manual", "6. Embedded sending and drafts"),

    # Lifecycle
    rule("get-envelope", r"\b(?:getEnvelope|get_envelope|GetEnvelope)\b", "Lifecycle", "getProperties", "direct", "7. Status, download, list"),
    rule("list-status", r"\b(?:listStatusChanges|list_status_changes|ListStatusChanges|listStatus|list_status)\b", "Lifecycle", "listDocuments", "direct", "7. Status, download, list"),
    rule("get-document", r"\b(?:getDocument|get_document|GetDocument)\b", "Lifecycle",
         "downloadDocument ('combined') or downloadAuditLog ('certificate')", "direct", "7. Status, download, list"),
    rule("void", r"""['"]voided['"]|\b(?:voidedReason|voided_reason|VoidedReason)\b""", "Lifecycle", "revokeDocument with a message", "change", "8. Remind, void, delete"),
    rule("resend", r"\b(?:resendEnvelope|resend_envelope|ResendEnvelope)\b", "Lifecycle", "remindDocument", "direct", "8. Remind, void, delete"),
    rule("purge", r"\b(?:purgeState|purge_state|PurgeState)\b", "Lifecycle", "deleteDocument (deletePermanently)", "direct", "8. Remind, void, delete"),

    # Webhooks
    rule("event-notification", r"\b(?:EventNotification|eventNotification|event_notification)\b", "Webhooks",
         "Account-level BoldSign webhook; remove from each send", "change", "webhooks.md"),
    rule("connect", r"\b(?:ConnectApi|ConnectCustomConfiguration|createConfiguration|create_configuration|CreateConfiguration)\b", "Webhooks",
         "BoldSign web app, Settings, Webhooks", "change", "webhooks.md"),
    rule("connect-hmac", r"(?i)X[-_]DocuSign[-_]Signature", "Webhooks",
         "X-BoldSign-Signature: HMAC-SHA256 of 't.body', see webhooks.md", "change", "webhooks.md", gated=False),
    rule("envelope-events", r"\b(?:envelopeEvents|envelope_events|EnvelopeEvents|recipientEvents|recipient_events|RecipientEvents|EnvelopeEvent|RecipientEvent)\b",
         "Webhooks", "BoldSign eventType values (Sent, Signed, Completed, Declined, Revoked, Expired, SendFailed...)", "change", "webhooks.md"),
]

ACCESSOR = re.compile(r"(?<![A-Za-z0-9_])(?:set|get|with)(?=[A-Z][a-z])")


def walk(root, excludes):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and d not in excludes and not d.startswith(".")]
        for name in filenames:
            yield os.path.join(dirpath, name), name


def read(path):
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return None
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def scan(root, excludes):
    result = {"root": os.path.abspath(root), "files_scanned": 0, "languages": Counter(),
              "packages": [], "findings": []}
    for path, name in walk(root, excludes):
        # Always report "/" separators so the output is the same on every OS.
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        ext = os.path.splitext(name)[1].lower()

        if name in MANIFESTS or name.endswith(".csproj") or name.endswith(".fsproj"):
            text = read(path)
            if text is None:
                continue
            if name.endswith((".csproj", ".fsproj")):
                lang, pat = "C#", r'Include="DocuSign\.eSign(?:\.dll)?"'
            else:
                lang, pat = MANIFESTS[name]
            m = re.search(pat, text)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                result["packages"].append({"file": rel, "line": line, "language": lang,
                                           "replace_with": BOLDSIGN_PACKAGE.get(lang, "")})
            if name != "package.json" and name != "composer.json":
                continue

        is_source = ext in SOURCE_EXT
        is_config = ext in CONFIG_EXT or name in CONFIG_NAMES
        if not (is_source or is_config):
            continue
        text = read(path)
        if text is None:
            continue
        result["files_scanned"] += 1
        lang = SOURCE_EXT.get(ext, "Config")
        is_ds = bool(DOCUSIGN_MARKER.search(text))
        connect_hmac_file = bool(is_source and re.search(r"docusign", text, re.IGNORECASE)
                                 and CONNECT_HMAC.search(text) and re.search(r"base64", text, re.IGNORECASE))
        if not is_ds and not connect_hmac_file and not OTHER_API.search(text) and not re.search(r"DOCUSIGN_|(?i:x[-_]docusign[-_]signature)", text):
            continue
        if is_source and is_ds:
            result["languages"][lang] += 1

        for lineno, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if not stripped:
                continue
            # Java / PHP / C# accessors: setRoutingOrder("1") -> RoutingOrder("1")
            accessor_free = ACCESSOR.sub("", line)
            for r in RULES:
                if r["gated"] and not (is_ds and is_source):
                    continue
                if not is_source and r["id"] not in ("base-url", "env-config", "connect-hmac"):
                    continue
                m = r["re"].search(line) or r["re"].search(accessor_free)
                if m:
                    result["findings"].append({
                        "file": rel, "line": lineno, "language": lang, "rule": r["id"],
                        "category": r["category"], "match": m.group(0).strip(),
                        "code": stripped[:160], "boldsign": r["boldsign"], "effort": r["effort"],
                        "reference": ("SKILL.md" if "SKILL.md" in r["section"]
                                      else "references/" + r["section"] if r["section"].endswith(".md")
                                      else REFERENCE.get(lang, "references/rest-and-status.md")),
                        "section": r["section"],
                    })
            if connect_hmac_file:
                m = CONNECT_HMAC.search(line)
                if m:
                    result["findings"].append({
                        "file": rel, "line": lineno, "language": lang, "rule": "connect-hmac-compute",
                        "category": "Webhooks", "match": m.group(0).strip(), "code": stripped[:160],
                        "boldsign": "Verify X-BoldSign-Signature: hex HMAC-SHA256 of 't.body' with a 300 s "
                                    "tolerance (WebhookUtility in Python, Java and PHP)",
                        "effort": "change", "reference": "references/webhooks.md", "section": "webhooks.md",
                    })
    result["languages"] = dict(result["languages"])
    return result


def summarize(res):
    f = res["findings"]
    return {
        "files_with_docusign": len({x["file"] for x in f}),
        "total_findings": len(f),
        "by_effort": dict(Counter(x["effort"] for x in f)),
        "by_category": dict(Counter(x["category"] for x in f)),
    }


def to_markdown(res):
    s = summarize(res)
    out = ["# DocuSign usage scan", "",
           "Root: `%s`  " % res["root"],
           "Files scanned: %d. Files with DocuSign usage: %d. Findings: %d." % (
               res["files_scanned"], s["files_with_docusign"], s["total_findings"]), ""]
    if not res["findings"] and not res["packages"]:
        out.append("No DocuSign usage found.")
        return "\n".join(out) + "\n"

    out += ["## Summary", "", "| Effort | Count |", "| --- | --- |"]
    for e in ("direct", "change", "manual"):
        out.append("| %s | %d |" % (e, s["by_effort"].get(e, 0)))
    out += ["", "| Category | Count |", "| --- | --- |"]
    for c, n in sorted(s["by_category"].items(), key=lambda kv: -kv[1]):
        out.append("| %s | %d |" % (c, n))

    if res["languages"]:
        out += ["", "## Languages", "", "| Language | Files | Reference |", "| --- | --- | --- |"]
        for lang, n in sorted(res["languages"].items(), key=lambda kv: -kv[1]):
            out.append("| %s | %d | `%s` |" % (lang, n, REFERENCE.get(lang, "")))

    if res["packages"]:
        out += ["", "## Packages to replace", "", "| File | Line | Language | Replace with |", "| --- | --- | --- | --- |"]
        for p in res["packages"]:
            out.append("| `%s` | %d | %s | %s |" % (p["file"], p["line"], p["language"], p["replace_with"]))

    manual = [x for x in res["findings"] if x["effort"] == "manual"]
    if manual:
        out += ["", "## Needs a decision (no direct equivalent)", ""]
        for x in manual:
            out.append("- `%s:%d` `%s`: %s" % (x["file"], x["line"], x["match"], x["boldsign"]))

    out += ["", "## Findings by file"]
    by_file = OrderedDict()
    for x in res["findings"]:
        by_file.setdefault(x["file"], []).append(x)
    for path, items in by_file.items():
        out += ["", "### `%s` (%s)" % (path, items[0]["language"]), "",
                "| Line | DocuSign | BoldSign | Effort | See |", "| --- | --- | --- | --- | --- |"]
        for x in items:
            out.append("| %d | `%s` | %s | %s | %s |" % (
                x["line"], x["match"].replace("|", "\\|"), x["boldsign"].replace("|", "\\|"),
                x["effort"], x["reference"] + ", " + x["section"] if x["section"][:1].isdigit() else x["reference"]))
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Find DocuSign SDK usage and map it to BoldSign.")
    ap.add_argument("path", help="Repository or folder to scan")
    ap.add_argument("--format", choices=("markdown", "json"), default="markdown")
    ap.add_argument("--exclude", nargs="*", default=[], help="Extra directory names to skip")
    ap.add_argument("--fail-on-found", action="store_true",
                    help="Exit with code 1 if any DocuSign usage remains (useful in CI after migration)")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.path):
        ap.error("not a directory: %s" % args.path)
    res = scan(args.path, set(args.exclude))
    if args.format == "json":
        res["summary"] = summarize(res)
        print(json.dumps(res, indent=2))
    else:
        sys.stdout.write(to_markdown(res))
    if args.fail_on_found and (res["findings"] or res["packages"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
