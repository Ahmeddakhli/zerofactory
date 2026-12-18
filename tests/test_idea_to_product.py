import subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from zerofactory.factory import Factory
from zerofactory.intake import build_prd, detect_domain
from zerofactory.planning import slice_prd
from zerofactory.policy import Policy, resolve_policy
from zerofactory.qa import guard_scan, run_qa
from zerofactory.scaffold import scaffold, preview_html


def git_repo(d):
    subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
    subprocess.run(["git", "-C", d, "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", d, "config", "user.name", "t"], check=True)
    Path(d, "README.md").write_text("hi\n")
    subprocess.run(["git", "-C", d, "add", "."], check=True)
    subprocess.run(["git", "-C", d, "commit", "-qm", "init"], check=True)


class TestIdeaToProduct(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = str(Path(self.tmp.name) / "app")
        git_repo(self.repo)
        self.f = Factory(str(Path(self.tmp.name) / "f.db"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_domain_and_prd_arabic_clinic(self):
        self.assertEqual(detect_domain("منصة حجز مواعيد عيادة أسنان"), "clinic")
        prd = build_prd("منصة حجز مواعيد عيادة أسنان مع تأكيد واتساب")
        self.assertTrue(prd.rtl)
        self.assertIn("Acceptance criteria", prd.to_markdown())
        self.assertTrue(prd.questions)

    def test_slices_have_dependencies_and_acceptance(self):
        slices = slice_prd(build_prd("متجر إلكتروني لبيع الملابس"))
        keys = {s.key for s in slices}
        for s in slices:
            self.assertTrue(s.acceptance)
            self.assertTrue(set(s.depends_on) <= keys)

    def test_idea_build_flow_requires_approval(self):
        out = self.f.idea("نظام حجز عيادة أسنان", self.repo)
        pid = out["project"]
        with self.assertRaises(PermissionError):
            self.f.build(pid)
        self.f.approve_prd(pid)
        built = self.f.build(pid)
        self.assertTrue(Path(built["preview"]).exists())
        self.assertTrue((Path(self.repo) / "PRD.md").exists())
        self.assertTrue((Path(self.repo) / "docs/DEPLOYMENT.md").exists())
        self.assertTrue((Path(self.repo) / "app/Models/Item.php").exists())
        self.assertGreaterEqual(len(built["tasks"]), 8)
        with self.assertRaises(PermissionError):  # approval single-use
            self.f.build(pid)
        self.assertIn("human-only", self.f.report(pid)["report"])

    def test_scaffold_never_overwrites_and_no_env(self):
        prd = build_prd("CRM للعملاء")
        target = Path(self.tmp.name) / "out"
        first = scaffold(target, prd)
        self.assertIn("preview.html", first["written"])
        self.assertFalse(any(".env" in w for w in first["written"]))
        second = scaffold(target, prd)
        self.assertTrue(second["skipped"])
        self.assertIn('dir="rtl"', preview_html(prd))

    def test_guard_scan_blocks_mass_assignment(self):
        Path(self.repo, "Bad.php").write_text("<?php Item::create($request->all());")
        result = guard_scan(self.repo)
        self.assertFalse(result["ok"])
        self.assertTrue(result["blocking"])

    def test_qa_clean_repo(self):
        result = run_qa(self.repo, Policy(), run_tests=False)
        self.assertTrue(result["ok"], result)
        self.assertIn("tools", result)

    def test_policy_deny_always_wins(self):
        merged = resolve_policy(Policy(max_files=50), Policy(max_files=5, forbidden=(".env*", "secret.txt")))
        self.assertEqual(merged.max_files, 5)
        self.assertIn("secret.txt", merged.forbidden)

    def test_lease_fencing(self):
        tid = self.f.create("T", "S", self.repo)
        fence = self.f.store.acquire_lease(tid, "a")
        with self.assertRaises(RuntimeError):
            self.f.store.acquire_lease(tid, "b")
        self.assertTrue(self.f.store.check_fencing(tid, "a", fence))
        self.f.store.release_lease(tid, "a")
        self.assertGreater(self.f.store.acquire_lease(tid, "b"), fence)

    def test_repair_manual_escalates_with_evidence(self):
        tid = self.f.create("Fix", "spec", self.repo)
        self.f.plan(tid, "p"); self.f.approve_spec(tid, "p")
        out = self.f.execute(tid, "p", "manual")
        Path(out["worktree"], "x.php").write_text("<?php $k='sk-12345678901234567890';")
        result = self.f.repair(tid, out["worktree"], "manual")
        self.assertFalse(result["ok"])
        self.assertTrue(self.f.store.evidence(tid))


if __name__ == "__main__":
    unittest.main()
