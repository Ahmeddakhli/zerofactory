import subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"src"))
from zerofactory.factory import Factory
from zerofactory.policy import Policy
from zerofactory.gates import check_diff, laravel_test_command

def git_repo(d):
    subprocess.run(["git","init","-q","-b","main",d],check=True)
    subprocess.run(["git","-C",d,"config","user.email","t@t"],check=True)
    subprocess.run(["git","-C",d,"config","user.name","t"],check=True)
    Path(d,"README.md").write_text("hi\n")
    subprocess.run(["git","-C",d,"add","."],check=True)
    subprocess.run(["git","-C",d,"commit","-qm","init"],check=True)

class TestFactory(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.repo=str(Path(self.tmp.name)/"app")
        git_repo(self.repo); self.f=Factory(str(Path(self.tmp.name)/"f.db"))
    def tearDown(self): self.tmp.cleanup()
    def test_policy_invariant(self):
        with self.assertRaises(ValueError): Policy(auto_merge=True)
        with self.assertRaises(ValueError): Policy(auto_deploy=True)
        self.assertFalse(Policy().path_allowed(".env"))
        self.assertTrue(Policy().path_allowed("app/Models/User.php"))
    def test_full_flow_draft_only(self):
        tid=self.f.create("Fix bug","Fix null crash","." if False else self.repo)
        self.f.plan(tid,"plan v1")
        with self.assertRaises(PermissionError): self.f.execute(tid,"plan v1")
        self.f.approve_spec(tid,"plan v1")
        out=self.f.execute(tid,"plan v1","manual")
        Path(out["worktree"],"fix.txt").write_text("fixed\n")
        v=self.f.verify(tid,out["worktree"],run_tests=False)
        self.assertTrue(v["ok"],v)
        self.f.approve_review(tid,"looks good")
        pr=self.f.publish_draft(tid,out["worktree"],out["branch"],"Fix bug","looks good",execute=False)
        self.assertTrue(pr["dry_run"]); self.assertIn("--draft",pr["command"])
        self.assertNotIn("merge"," ".join(pr["command"]))
    def test_approval_single_use_and_digest_bound(self):
        tid=self.f.create("T","S",self.repo); self.f.plan(tid,"p"); self.f.approve_spec(tid,"p")
        self.f.execute(tid,"p")
        tid2=self.f.create("T2","S",self.repo); self.f.plan(tid2,"p")
        with self.assertRaises(PermissionError): self.f.execute(tid2,"p")  # approval was for tid
    def test_secret_gate(self):
        Path(self.repo,"x.php").write_text("<?php $k='sk-12345678901234567890abcd';\n")
        r=check_diff(self.repo,Policy()); self.assertFalse(r["ok"])
    def test_laravel_detection(self):
        Path(self.repo,"artisan").write_text("#!/usr/bin/env php\n")
        self.assertEqual(laravel_test_command(self.repo),["php","artisan","test"])
    def test_kill_switch(self):
        tid=self.f.create("T","S",self.repo); self.f.store.kill_switch(True)
        with self.assertRaises(RuntimeError): self.f.plan(tid,"p")
if __name__=="__main__": unittest.main()
