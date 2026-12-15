#!/usr/bin/env python3
# Usage: python3 evals/harness/run_migrated_python.py path/to/migrated/sign.py  (needs: pip install boldsign==4.0.0)
"""Import a migrated Python file and run send() against the real boldsign SDK.
API methods are replaced by stubs that check the call fits the real signature.
Model constructors reject unknown field names (the SDK silently ignores them by default)."""
import importlib.util, inspect, sys, types, os
import boldsign
from pydantic import BaseModel
_orig = BaseModel.__init__
def strict(self, *a, **kw):
    c = type(self)
    if c.__module__.startswith("boldsign"):
        known = set(c.model_fields) | {f.alias for f in c.model_fields.values() if f.alias}
        bad = set(kw) - known
        if bad: raise TypeError(f"{c.__name__} has no field(s) {sorted(bad)}")
    _orig(self, *a, **kw)
BaseModel.__init__ = strict
calls = []
for name in dir(boldsign):
    cls = getattr(boldsign, name)
    if not (isinstance(cls, type) and name.endswith("Api")): continue
    for m, fn in list(vars(cls).items()):
        if m.startswith("_") or not callable(fn) or m.endswith(("_with_http_info", "_without_preload_content")): continue
        def make(m=m, fn=fn, name=name):
            sig = inspect.signature(fn)
            def stub(self, *a, **kw):
                sig.bind(self, *a, **kw); calls.append(f"{name}.{m}")
                return types.SimpleNamespace(document_id="D1", sign_link="https://l", send_url="https://s", roles=[])
            return stub
        setattr(cls, m, make())
os.environ.setdefault("BOLDSIGN_API_KEY", "dummy")
spec = importlib.util.spec_from_file_location("mod", sys.argv[1]); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
try:
    params = inspect.signature(mod.send).parameters
    args = {"api_key": "k", "file_path": "x.pdf"}
    mod.send(**{k: v for k, v in args.items() if k in params})
    print("RUN OK")
except Exception as e:
    print("RUN FAIL:", type(e).__name__, e)
print("\n".join(calls))
