import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from catalog import CATALOG
from decisions import brief, parse, validate
from experiment import ROOT, study
from workflow import run


def plan(*ids):
    return {"case":"trial", "scene":"low sun", "goal":"see shadow detail",
            "run":[{"id":key, "why":"test independently"} for key in ids]}


class Decisions(unittest.TestCase):
    def test_menu(self):
        menu = brief("dry","inspect", {"status":"HOLD"})
        self.assertEqual(list(menu["technologies"]), [f"D3-{n:02d}" for n in range(1,13)])
        self.assertEqual(menu["previous"]["status"], "HOLD")
        self.assertEqual(len({item[0] for item in CATALOG.values()}), 12)

    def test_bad_targets(self):
        for p in [plan("os.system"), plan("../probe"), plan("D3-00"), plan("D3-01","D3-01"),
                  dict(plan("D3-09"), defer={"D3-09":"wait"}), dict(plan(), code="anything"),
                  dict(plan(), case="../../repo"), dict(plan(), scene=" "),
                  dict(plan(), skip={"D3-22":"unknown"}),dict(plan(), run="*")]:
            with self.subTest(p=p), self.assertRaises(ValueError):
                validate(p)

    def test_amount(self):
        for x in [True, False, 0, 1.1, -1, "0.2", None, float("inf"), float("nan")]:
            p = plan("D3-12")
            p["run"][0]["amount"] = x
            with self.subTest(x=x), self.assertRaises(ValueError):
                parse(json.dumps(p))

    def test_no_ambiguous_or_empty_reason(self):
        with self.assertRaises(ValueError):
            parse('{"run":[], "run":[]}')
        with self.assertRaises(ValueError):
            validate(dict(plan(), skip={"D3-01":""}))

    def test_bundled_plans(self):
        for path in (ROOT / "plans").glob("*.json"):
            parse(path.read_text())


class Execution(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)

    def test_stop_is_real(self):
        with patch("workflow.run_selections", side_effect=AssertionError):
            result = run(plan(), self.out, render=True)
        self.assertEqual(result["status"], "STOP")
        self.assertFalse(list(self.out.glob("review*")))
        self.assertEqual(len(result["deferred"]), 12)

    def test_fresh_process_imports_only_choice(self):
        code = """import json, sys
from pathlib import Path
from workflow import run
from decisions import parse
run(parse(sys.stdin.read()), Path(sys.argv[1]))
print(json.dumps([s for s in sys.modules if s.startswith("modules.d3_")]))"""
        loaded = subprocess.check_output([sys.executable, "-B", "-c", code, str(self.out)],
                                         cwd=ROOT, input=json.dumps(plan("D3-08")), text=True)
        self.assertEqual(json.loads(loaded), ["modules.d3_08_glints"])

    def test_all_builds_in_isolation(self):
        p = plan(*reversed(CATALOG))
        result = run(p, self.out)
        self.assertEqual(result["selected"], list(reversed(CATALOG)))
        self.assertEqual(result["mode"], "BUILD ONLY")
        js, _ = study()
        pages = []
        for key, (module, _, _) in CATALOG.items():
            edited = importlib.import_module("modules."+module).apply(js, .5)
            self.assertNotEqual(js, edited)
            self.assertIn(edited, (self.out/result["evidence"][key]["result"]["html"]).read_text())
            pages.append(edited)
        self.assertEqual(len(set(pages)), 12)

    def test_reuse_only_unchanged(self):
        p = plan("D3-11","D3-05")
        a = run(p, self.out)
        b = run(p, self.out)
        self.assertEqual(a["review"], b["review"])
        self.assertEqual(b["reused"], ["baseline","D3-11","D3-05"])
        p["run"][0]["why"] = "clarified hypothesis"
        c = run(p, self.out)
        self.assertNotEqual(c["review"], a["review"])
        self.assertEqual(c["reused"], b["reused"])
        p["run"][1]["amount"] = .9
        self.assertEqual(run(p,self.out)["reused"], ["baseline","D3-11"])

    def test_hold_on_artifact_edit(self):
        p = plan("D3-10")
        result = run(p,self.out)
        (self.out/result["evidence"]["D3-10"]["result"]["html"]).write_text("broken")
        with self.assertRaises(ValueError):
            run(dict(p,case="retry"), self.out)
        self.assertFalse(list(self.out.glob("review-retry*")))

    def test_hold_on_record_edit(self):
        p = plan("D3-11")
        result = run(p,self.out)
        path = self.out/result["evidence"]["D3-11"]["record"]
        path.write_text(path.read_text().replace('"ok"','"invalid"'))
        with self.assertRaises(ValueError):
            run(dict(p,case="retry"),self.out)
        self.assertFalse(list(self.out.glob("review-retry*")))

    def test_compile_failure_preserves_successful_sibling(self):
        import modules.d3_01_volumetric as dust
        p = plan("D3-01","D3-04")
        with patch.object(dust, "apply", return_value="bad {"):
            with self.assertRaises(ValueError):
                run(p,self.out)
        self.assertFalse(list(self.out.glob("review*")))
        self.assertEqual(run(p,self.out)["reused"], ["baseline","D3-04"])

    def test_stdin_and_bad_exit(self):
        for payload, code in [(json.dumps(plan("D3-02")), 0), (json.dumps(plan("__x__")),1)]:
            cmd = [sys.executable,"-B","workflow.py","run","-","--out",str(self.out)]
            r = subprocess.run(cmd, input=payload, capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(r.returncode,code)
            if code:
                self.assertIn("HOLD",r.stderr)
            else:
                self.assertEqual(json.loads(r.stdout)["selected"], ["D3-02"])


if __name__ == "__main__":
    unittest.main()
