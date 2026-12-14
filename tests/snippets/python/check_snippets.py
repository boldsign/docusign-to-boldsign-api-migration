"""Run every '# BoldSign' Python block in BoldSign/references/python.md against the real SDK.

API calls are intercepted: each method must exist on the real API class and accept the
arguments given. Model constructors reject unknown field names, because the SDK itself
silently ignores them (a typo would otherwise pass).

    pip install -r tests/snippets/python/requirements.txt
    python3 tests/snippets/python/check_snippets.py
"""
import inspect, pathlib, re, sys, types
import boldsign
from pydantic import BaseModel

_orig_init = BaseModel.__init__
def strict_init(self, *a, **kw):
    cls = type(self)
    if cls.__module__.startswith("boldsign"):
        known = set(cls.model_fields) | {f.alias for f in cls.model_fields.values() if f.alias}
        unknown = set(kw) - known
        if unknown:
            raise TypeError(f"{cls.__name__} has no field(s) {sorted(unknown)}")
    _orig_init(self, *a, **kw)
BaseModel.__init__ = strict_init

DEFAULT = pathlib.Path(__file__).resolve().parents[3] / "BoldSign" / "references" / "python.md"
md = open(sys.argv[1] if len(sys.argv) > 1 else DEFAULT).read()
blocks = [b for b in re.findall(r"```python\n(.*?)```", md, re.S) if b.lstrip().startswith("# BoldSign")]

class Checked:
    def __init__(self, cls): self.cls = cls
    def __getattr__(self, name):
        fn = getattr(self.cls, name)  # AttributeError if the method does not exist
        sig = inspect.signature(fn)
        def call(*a, **kw):
            sig.bind(None, *a, **kw)   # TypeError if args do not fit
            print(f"  ok {self.cls.__name__}.{name}")
            ns = types.SimpleNamespace(document_id="DOC1", send_url="u", sign_link="l", status="InProgress",
                                       roles=[types.SimpleNamespace(name="Employee", index=1)])
            return ns
        return call

g = {"boldsign": boldsign, "os": __import__("os"),
     "document_api": Checked(boldsign.DocumentApi), "template_api": Checked(boldsign.TemplateApi),
     "document_id": "DOC1", "redirect": lambda u: u, "signer": None}
import os; os.environ.setdefault("BOLDSIGN_API_KEY", "dummy")
fails = 0
for i, b in enumerate(blocks, 1):
    code = b.replace("return redirect(", "_ = (")
    code = code.replace("with boldsign.ApiClient(configuration) as api_client:\n    document_api = boldsign.DocumentApi(api_client)\n    template_api = boldsign.TemplateApi(api_client)\n", "")
    try:
        exec(compile(code, f"block{i}", "exec"), g)
        print(f"block {i}: ok")
    except Exception as e:
        fails += 1
        print(f"block {i}: FAIL {type(e).__name__}: {e}")
        print(code[:300])
print("blocks:", len(blocks), "fails:", fails)
sys.exit(1 if fails or not blocks else 0)
