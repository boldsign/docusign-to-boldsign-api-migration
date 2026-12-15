"""Collect every '// BoldSign' TypeScript block from BoldSign/references/nodejs.md, plus the
Node.js webhook handler from webhooks.md, into check.ts and wh.ts for `tsc --strict`.

    npm install
    npm run check
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
REF = ROOT / "BoldSign" / "references"
HERE = pathlib.Path(__file__).resolve().parent

md = (REF / "nodejs.md").read_text()
blocks = [b for b in re.findall(r"```ts\n(.*?)```", md, re.S) if b.lstrip().startswith("// BoldSign")]
names, body = set(), []
for i, b in enumerate(blocks):
    lines = []
    for ln in b.splitlines():
        m = re.match(r"\s*import \{([^}]*)\} from 'boldsign';", ln)
        if m:
            names.update(x.strip() for x in m.group(1).split(",") if x.strip())
            continue
        if ln.startswith("import "):
            continue
        lines.append(ln)
    code = "\n".join(lines)
    # Blocks 0 and 1 (client setup) share scope; later blocks are scoped so names can repeat.
    body.append(code if i <= 1 else "{\n" + code + "\n}")
out = "import * as fs from 'fs';\nimport { %s } from 'boldsign';\n" % ", ".join(sorted(names))
out += "declare const res: { redirect(u: string): void };\ndeclare const documentId: string;\n"
# roleIndexFor is defined in section 4 and reused in section 6; blocks are scoped, so declare it.
out += "declare function roleIndexFor(templateId: string, roleName: string): Promise<number>;\n"
out += "async function main() {\n" + "\n".join(body) + "\n}\nmain();\n"
(HERE / "check.ts").write_text(out)

wh = (REF / "webhooks.md").read_text()
node = re.search(r"### Node\.js.*?```ts\n(.*?)```", wh, re.S)
if not node:
    sys.exit("Node.js webhook block not found in webhooks.md")
(HERE / "wh.ts").write_text(node.group(1) + "\nexport default app;\n")
print(f"check.ts: {len(blocks)} blocks; wh.ts written")
