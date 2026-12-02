import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "review-code" / "scripts"))
import slop_scan  # noqa: E402


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class QualityBarGuideTests(unittest.TestCase):
    def test_skills_point_to_their_guides(self):
        self.assertIn("`references/anti-slop.md`", read("design-ui", "SKILL.md"))
        self.assertIn("`references/craft.md`", read("build-feature", "SKILL.md"))
        self.assertIn("scripts/slop_scan.py", read("review-code", "SKILL.md"))

    def test_router_has_quality_rule_and_craft_report_line(self):
        router = read("dev-lead", "SKILL.md")
        self.assertIn("**Quality bar.**", router)
        self.assertIn("Never invent", router)
        self.assertIn("**Craft:**", router)

    def test_anti_slop_guide_keeps_its_shape(self):
        text = read("design-ui", "references", "anti-slop.md")
        for heading in ("## 1. The rule, and the trap in it", "## 2. The tells and what to do instead",
                        "## 3. Craft details", "## 4. Audit before hand-off", "## 5. When the user asks for a trope"):
            with self.subTest(heading=heading):
                self.assertIn(heading, text)
        # every row of the tells table must offer a replacement, not only a ban
        rows = [l for l in text.splitlines() if l.startswith("| ") and not l.startswith(("| Area", "|--"))]
        self.assertGreaterEqual(len(rows), 8)
        for row in rows:
            with self.subTest(row=row[:30]):
                self.assertEqual(len([c for c in row.strip("|").split("|") if c.strip()]), 3)

    def test_craft_guide_covers_invention_backend_frontend_and_checklist(self):
        text = read("build-feature", "references", "craft.md")
        for heading in ("## 1. Never invent", "### Both backend and frontend", "### Backend", "### Frontend code",
                        "## 3. Check your own diff before reporting"):
            with self.subTest(heading=heading):
                self.assertIn(heading, text)

    def test_skills_stay_standalone(self):
        # a skill may name another skill, but must not link into its folder
        for skill in ("design-ui", "build-feature", "review-code", "test-feature", "write-docs"):
            text = read(skill, "SKILL.md")
            with self.subTest(skill=skill):
                self.assertNotIn("../", text)


class SlopScanTests(unittest.TestCase):
    def scan(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, content in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            findings, metrics, scanned = slop_scan.scan(root)
        return {f.rule for f in findings}, metrics, scanned

    def test_flags_the_mechanical_tells(self):
        rules, _, _ = self.scan({
            "a.js": "// ... rest of the code\ntry { x() } catch (e) {}\nconst q = `SELECT * FROM t WHERE id = ${id}`;\n",
            "b.html": '<h1>Welcome to Acme</h1><div onClick="go()">Go</div><img src="a.png">'
                      '<style>.h{background:linear-gradient(#667eea,#764ba2);transition:all .3s}</style>',
            "c.py": "def f():\n    try:\n        g()\n    except Exception:\n        pass\n",
        })
        for rule in ("truncation-marker", "empty-catch", "sql-interpolation", "welcome-heading", "placeholder-content",
                     "clickable-div", "img-no-alt", "purple-gradient", "transition-all"):
            with self.subTest(rule=rule):
                self.assertIn(rule, rules)

    def test_clean_code_has_no_findings(self):
        rules, _, scanned = self.scan({
            "invoices.py": "def find(conn, invoice_id):\n"
                           "    return conn.execute('SELECT id FROM invoices WHERE id = ?', (invoice_id,)).fetchone()\n",
            "page.html": '<style>:root{--p:#1F4E79} a:focus-visible{outline:2px solid var(--p)}</style>'
                         '<button type="button">Mark paid</button><img src="a.png" alt="Ledger page">',
        })
        self.assertEqual(scanned, 2)
        self.assertEqual(rules, set())

    def test_blue_brand_gradient_is_not_flagged(self):
        rules, _, _ = self.scan({"s.css": ".a{background:linear-gradient(#1F4E79,#2563eb)}"})
        self.assertNotIn("purple-gradient", rules)

    def test_prose_comments_are_not_commented_out_code(self):
        rules, _, _ = self.scan({"a.py": "# if the user is anonymous we skip the check\n# from the docs: see section 3\n"
                                          "# return value is cached for an hour\n"})
        self.assertNotIn("commented-out-code", rules)

    def test_test_files_are_exempt_from_fixture_rules(self):
        rules, _, _ = self.scan({"tests/test_a.js": 'const mockData = {name: "John Doe"}; console.log("x");'})
        self.assertEqual(rules, set())

    def test_slop_ok_marker_silences_a_deliberate_choice(self):
        rules, _, _ = self.scan({"cli.js": 'console.log("usage: tool <file>"); // slop-ok: CLI prints on purpose\n'})
        self.assertNotIn("debug-output", rules)

    def test_placeholder_credentials_are_ignored_but_real_looking_keys_are_not(self):
        rules, _, _ = self.scan({"a.js": 'const password = "YOUR_PASSWORD_HERE";'})
        self.assertNotIn("hardcoded-credential", rules)
        rules, _, _ = self.scan({"b.js": 'const k = "sk-abcdefghijklmnopqrstuvwxyz123456";'})
        self.assertIn("secret", rules)

    def test_css_sprawl_metric_counts_distinct_values(self):
        css = "".join(f".c{i}{{border-radius:{i + 1}px}}" for i in range(6))
        _, metrics, _ = self.scan({"s.css": css})
        self.assertTrue(any("border-radius" in m for m in metrics))

    def test_skips_dependency_folders(self):
        rules, _, scanned = self.scan({"node_modules/x/index.js": "try { a() } catch (e) {}", "ok.js": "const a = 1;"})
        self.assertEqual(scanned, 1)
        self.assertEqual(rules, set())

    def test_strict_exit_code_follows_high_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "a.js").write_text("// ... rest of the code\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(slop_scan.main([tmp, "--strict"]), 1)
                self.assertEqual(slop_scan.main([tmp]), 0)


if __name__ == "__main__":
    unittest.main()
