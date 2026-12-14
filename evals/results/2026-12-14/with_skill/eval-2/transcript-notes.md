# Transcript notes

1. Read `<repo>/BoldSign/SKILL.md`
2. Read `<repo>/evals/fixtures/python/sign.py`
3. `find <repo>/BoldSign -type f` (listed skill files)
4. Read `<repo>/BoldSign/references/python.md`
5. `python3 scripts/scan_docusign.py <repo>/evals/fixtures/python --format markdown` (28 findings: 14 direct, 11 change, 3 manual. Manual: CompositeTemplate, composite_templates, formula_tabs)
6. `ls -la` + `cat requirements.txt` in the fixture dir (flask 3.0.0, docusign-esign 3.25.0)
7. Wrote `sign.py` and `requirements.txt` to the output dir. Ran `python3 -m py_compile sign.py` (ok) and removed `__pycache__`
8. Wrote `response.md` and `transcript-notes.md`

Webhooks and rest-and-status references were not read, because the fixture has no webhook or REST usage. No live API calls were made.
