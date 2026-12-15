"""Collect every BoldSign C# block from BoldSign/references/csharp.md into Check.cs, and the
C# webhook handler from BoldSign/references/webhooks.md into WebhookController.cs, so they can
be compiled with `dotnet build` against the published BoldSign.Api NuGet package.

    python build.py && dotnet build -nologo -v q && dotnet run --no-build

Each snippet becomes its own method, so snippets that reuse names such as `signer` or
`sendRequest` do not clash. Names a snippet uses but does not declare (the API client, a file,
a form field) are class fields, the same context the other languages' checks provide.
DocuSign "before" blocks are skipped: they need the DocuSign SDK, not BoldSign.
"""
import pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
REFS = HERE.parents[2] / "BoldSign" / "references"


def is_docusign(block):
    first = next((l.strip() for l in block.splitlines() if l.strip()), "")
    return (first.lower().startswith("// docusign") or "docusign.esign" in block.lower()
            or "envelopesApi" in block)


md = (REFS / "csharp.md").read_text(encoding="utf-8")
blocks = [b for b in re.findall(r"```csharp\n(.*?)```", md, re.S) if not is_docusign(b)]

usings, members, methods = set(), [], []
for i, b in enumerate(blocks, 1):
    body = []
    for ln in b.splitlines():
        if re.match(r"^using [A-Za-z0-9_.]+;\s*$", ln):
            usings.add(ln.strip())
        else:
            body.append(ln)
    code = "\n".join(body).strip("\n")
    first = next((l for l in body if l.strip() and not l.strip().startswith("//")), "")
    if re.match(r"^(public|private|internal|static)\b", first):
        members.append(code)            # a whole method, such as the rate-limit helper
    else:
        methods.append(f"    // csharp.md block {i}\n    async Task Block{i}()\n    {{\n{code}\n        await Task.CompletedTask;\n    }}")

usings |= {"using BoldSign.Api;", "using BoldSign.Model;", "using System;", "using System.IO;",
           "using System.Linq;", "using System.Collections.Generic;", "using System.Threading.Tasks;"}

src = "\n".join(sorted(usings)) + """

#pragma warning disable CS0168, CS0219, CS1998, CS8321
// Context shared by the snippets (declared here, never used at run time).
public partial class Check
{
    ApiClient apiClient = null;
    DocumentClient documentClient = null;
    TemplateClient templateClient = null;
    string documentId = "D";
    IDocumentFile documentFile = null;
    FormField signatureField = null, signatureField2 = null, field1 = null, field2 = null;
    SendForSign sendForSign = null;
    DocumentSigner signer = null;
"""
src += "\n\n".join(members) + "\n\n" + "\n\n".join(methods) + "\n}\n"
(HERE / "Check.cs").write_text(src, encoding="utf-8")

# Webhook handler: wrap the action method in a controller with the _config field it uses.
wmd = (REFS / "webhooks.md").read_text(encoding="utf-8")
handler = re.search(r"### C# \(ASP\.NET Core\)\s*```csharp\n(.*?)```", wmd, re.S).group(1)
(HERE / "WebhookController.cs").write_text("""using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;

// webhooks.md "C# (ASP.NET Core)" handler, unchanged, inside a controller.
public class WebhookController : ControllerBase
{
    private readonly IConfiguration _config;
    public WebhookController(IConfiguration config) { _config = config; }

""" + handler + "}\n", encoding="utf-8")

print(f"Check.cs: {len(blocks)} blocks ({len(members)} members); WebhookController.cs written")
