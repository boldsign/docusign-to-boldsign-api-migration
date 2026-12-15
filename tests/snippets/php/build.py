"""Collect every '// BoldSign' PHP block from BoldSign/references/php.md into check.php.
Each API call is checked against the real boldsign-php method (it must exist and take that
many arguments); nothing is sent.

    composer install
    python3 build.py && php check.php
"""
import pathlib, re, sys
HERE = pathlib.Path(__file__).resolve().parent
md = (HERE.parents[2] / "BoldSign" / "references" / "php.md").read_text()
blocks = [b for b in re.findall(r"```php\n(.*?)```", md, re.S) if b.lstrip().startswith("// BoldSign")]
uses, code = set(), []
for b in blocks:
    out = []
    for ln in b.splitlines():
        if ln.startswith("use "):
            g = re.match(r"use ([\\\w]+)\\\{([^}]*)\};", ln)
            if g:
                for name in g.group(2).split(","):
                    uses.add(f"use {g.group(1)}\\{name.strip()};")
            else:
                uses.add(ln.strip())
            continue
        out.append(ln)
    code.append("\n".join(out))
pre = r'''<?php
require __DIR__ . '/vendor/autoload.php';
%s
class Stub { public function __call($n, $a) { return match($n) {
    'getRoles' => [new class { function getName(){return 'Employee';} function getIndex(){return 1;} }],
    default => 'X' }; } }
class Checked {
    public function __construct(private object $real) {}
    public function __call($name, $args) {
        $m = new ReflectionMethod($this->real, $name);           // throws if missing
        if (count($args) < $m->getNumberOfRequiredParameters() || count($args) > $m->getNumberOfParameters())
            throw new Exception("bad arg count for $name");
        echo "  ok " . get_class($this->real) . "::$name\n";
        return new Stub();
    }
}
putenv('BOLDSIGN_API_KEY=dummy');
$documentId = 'D';
''' % "\n".join(sorted(uses))
body = code[0] + "\n$documentApi = new Checked($documentApi);\n$templateApi = new Checked($templateApi);\n"
body += "\n".join(code[1:])
body = body.replace("function roleIndexFor(TemplateApi $templateApi", "function roleIndexFor($templateApi")
body = body.replace("header('Location: '", "echo ('Location: '")
(HERE / "check.php").write_text(pre + body + "\necho \"done\\n\";\n")
print(f"check.php: {len(blocks)} blocks")
