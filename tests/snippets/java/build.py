"""Collect every '// BoldSign' Java block from BoldSign/references/java.md into Check.java
so it can be compiled with javac against the published boldsign-java SDK.

    mvn -q dependency:copy-dependencies -DoutputDirectory=lib
    python3 build.py && javac -d out -cp "lib/*" Check.java WebhookTest.java
    java -cp "out:lib/*" WebhookTest
"""
import pathlib, re, sys
HERE = pathlib.Path(__file__).resolve().parent
md = (HERE.parents[2] / "BoldSign" / "references" / "java.md").read_text()
blocks = [b for b in re.findall(r"```java\n(.*?)```", md, re.S) if b.lstrip().startswith("// BoldSign")]
imports, members, body = set(), [], []
for i, b in enumerate(blocks):
    lines = b.splitlines(); stmts = []; j = 0
    while j < len(lines):
        ln = lines[j]
        if ln.startswith("import "):
            imports.add(ln); j += 1; continue
        if re.match(r"^(static |private |int |public )", ln):
            if ln.rstrip().endswith(";"):
                members.append(ln); j += 1; continue
            m = [ln]; j += 1
            while j < len(lines) and lines[j] != "}":
                m.append(lines[j]); j += 1
            m.append("}"); j += 1
            members.append("\n".join(m)); continue
        stmts.append(ln); j += 1
    code = "\n".join(stmts)
    code = code if i <= 1 else code.replace("DocumentCreated created ", "DocumentCreated created%d " % i)
    body.append(code if i <= 1 else "{\n" + code + "\n}")
src = "\n".join(sorted(imports | {"import com.boldsign.*;", "import com.boldsign.api.*;", "import com.boldsign.model.*;", "import java.io.File;", "import java.util.*;", "import java.net.URI;", "import java.time.OffsetDateTime;"}))
src += "\npublic class Check {\nTemplateApi templateApi;\nString documentId = \"D\";\n" + "\n".join(members)
src += "\nvoid run() throws Exception {\n" + "\n".join(body) + "\n}\n}\n"
(HERE / "Check.java").write_text(src)
print(f"Check.java: {len(blocks)} blocks")
