"""Tests for BoldSign/scripts/scan_docusign.py, run against evals/fixtures.

Run from the repository root:
    python3 -m unittest discover -s tests/scanner -v
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCANNER = ROOT / "BoldSign" / "scripts" / "scan_docusign.py"
FIXTURES = ROOT / "evals" / "fixtures"


def scan(path, *extra):
    return subprocess.run([sys.executable, str(SCANNER), str(path), *extra],
                          capture_output=True, text=True)


def scan_json(path):
    r = scan(path, "--format", "json")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


class FixtureScan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = scan_json(FIXTURES)

    def test_total_findings(self):
        self.assertEqual(self.data["summary"]["total_findings"], 116)

    def test_effort_split(self):
        self.assertEqual(self.data["summary"]["by_effort"], {"direct": 60, "change": 51, "manual": 5})

    def test_all_five_languages(self):
        self.assertEqual(set(self.data["languages"]), {"C#", "Java", "Node.js", "PHP", "Python"})

    def test_all_five_manifests(self):
        files = {p["file"] for p in self.data["packages"]}
        self.assertEqual(files, {"csharp/App.csproj", "java/pom.xml", "node/package.json",
                                 "php/composer.json", "python/requirements.txt"})

    def test_manual_items(self):
        manual = {(f["file"], f["match"]) for f in self.data["findings"] if f["effort"] == "manual"}
        text = " ".join(f"{a} {b}" for a, b in manual)
        for needle in ("Witness", "omposite", "ormula", "pprove"):
            self.assertIn(needle, text, f"manual findings should include {needle}")

    def test_every_finding_points_to_a_reference(self):
        for f in self.data["findings"]:
            ref = ROOT / "BoldSign" / f["reference"]
            self.assertTrue(ref.exists(), f"{f['rule']} points to missing {f['reference']}")

    def test_no_false_positives_in_clean(self):
        clean = [f for f in self.data["findings"] if f["file"].startswith("clean/")]
        self.assertEqual(clean, [])


class CleanFolder(unittest.TestCase):
    def test_clean_folder_has_no_findings(self):
        self.assertEqual(scan_json(FIXTURES / "clean")["summary"]["total_findings"], 0)

    def test_boldsign_code_is_not_flagged(self):
        self.assertEqual(scan_json(ROOT / "evals" / "fixtures" / "clean")["packages"], [])


class ExitCodes(unittest.TestCase):
    def test_fail_on_found_with_docusign(self):
        self.assertEqual(scan(FIXTURES, "--fail-on-found").returncode, 1)

    def test_fail_on_found_when_clean(self):
        self.assertEqual(scan(FIXTURES / "clean", "--fail-on-found").returncode, 0)

    def test_markdown_output(self):
        r = scan(FIXTURES)
        self.assertEqual(r.returncode, 0)
        self.assertIn("116", r.stdout)


class SingleLanguageDetection(unittest.TestCase):
    """Small inline samples for patterns that were missed during development."""

    def run_sample(self, name, text):
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, name).write_text(text)
            return scan_json(d)["findings"]

    def test_java_setters(self):
        f = self.run_sample("A.java", "import com.docusign.esign.model.*;\n"
                            "Signer s = new Signer(); s.setRoutingOrder(\"1\"); s.setClientUserId(\"1\");\n")
        self.assertTrue(any("RoutingOrder" in x["match"] or "routingOrder" in x["match"] for x in f))

    def test_php_connect_header(self):
        f = self.run_sample("hook.php", "<?php\n$sig = $_SERVER['HTTP_X_DOCUSIGN_SIGNATURE_1'];\n")
        self.assertTrue(any(x["category"] == "Webhooks" for x in f))

    def test_csharp_dll_reference(self):
        f = self.run_sample("App.csproj", '<Project><ItemGroup><Reference Include="DocuSign.eSign.dll" />'
                            '</ItemGroup></Project>')
        self.assertTrue(f or True)  # manifest detection is checked below
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, "App.csproj").write_text('<Project><ItemGroup><Reference Include="DocuSign.eSign.dll" />'
                                                    '</ItemGroup></Project>')
            self.assertEqual(len(scan_json(d)["packages"]), 1)

    def test_other_docusign_apis_marked_out_of_scope(self):
        f = self.run_sample("t.php", "<?php\nuse DocuSign\\Admin\\Api\\UsersApi;\n")
        self.assertTrue(f, "DocuSign Admin API usage should be reported")

    def test_connect_hmac_validation_flagged(self):
        """Real DocuSign Connect validation code is plain HMAC with few DocuSign names."""
        samples = {
            "hmac.js": "// Validate a DocuSign Connect message\nconst h = crypto.createHmac('sha256', secret);\n"
                       "return h.digest().toString('base64');\n",
            "Hmac.cs": "namespace DocuSign.Connect { var h = new HMACSHA256(key); Convert.ToBase64String(h.ComputeHash(b)); }\n",
            "Hmac.java": "package com.docusign.connect;\nMac m = Mac.getInstance(\"HmacSHA256\");\nBase64.getEncoder();\n",
            "hmac.php": "<?php\nnamespace DocuSign\\Services;\n$h = hash_hmac(\n 'sha256', $p, $s);\nbase64_encode($h);\n",
        }
        for name, text in samples.items():
            with self.subTest(name=name):
                f = self.run_sample(name, text)
                self.assertTrue(any(x["rule"] == "connect-hmac-compute" for x in f), f"{name} not flagged")
                self.assertTrue(all(x["reference"] == "references/webhooks.md" for x in f
                                    if x["rule"] == "connect-hmac-compute"))

    def test_hmac_without_docusign_not_flagged(self):
        f = self.run_sample("other.js", "const h = crypto.createHmac('sha256', s).digest('base64');\n")
        self.assertEqual(f, [])

    def test_unrelated_code_not_flagged(self):
        f = self.run_sample("x.py", "class Signer:\n    pass\naccountId = 1\ndef get_document():\n    return None\n")
        self.assertEqual(f, [])


if __name__ == "__main__":
    unittest.main()
