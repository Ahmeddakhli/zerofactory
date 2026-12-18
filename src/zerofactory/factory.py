from __future__ import annotations
import subprocess
from pathlib import Path
from .executors import EXECUTORS
from .gates import check_diff, laravel_test_command, run_gate_command
from .policy import Policy
from .store import Store

class Factory:
    """Deterministic state machine (Symphony-style states). LangGraph is an
    optional adapter later; the core needs zero dependencies and zero cost."""
    def __init__(self, db="factory.sqlite3", policy: Policy | None = None):
        self.store=Store(db); self.policy=policy or Policy()
    def _guard(self):
        if self.store.kill_switch(): raise RuntimeError("Kill switch is ON")
    def create(self,title,spec,repo): return self.store.create_task(title,spec,repo)
    def plan(self,tid,plan_text):
        self._guard(); self.store.transition(tid,"planning")
        self.store.event(tid,"plan",{"plan":plan_text})
        self.store.transition(tid,"awaiting_spec_approval"); return plan_text
    def approve_spec(self,tid,plan_text):
        return self.store.approve(tid,"spec",{"plan":plan_text})
    def worktree(self,tid):
        task=self.store.get(tid); repo=Path(task["repo"]).resolve()
        wt=repo.parent/f".factory-worktrees/{tid}"; branch=f"factory/{tid}"
        wt.parent.mkdir(parents=True,exist_ok=True)
        if not wt.exists():
            subprocess.run(["git","-C",str(repo),"worktree","add","-b",branch,str(wt)],
                           check=True,capture_output=True,text=True)
        return str(wt),branch
    def execute(self,tid,plan_text,executor="manual"):
        self._guard()
        if not self.store.consume_approval(tid,"spec",{"plan":plan_text}):
            raise PermissionError("No unused digest-bound spec approval")
        self.store.transition(tid,"implementing")
        wt,branch=self.worktree(tid)
        result=EXECUTORS[executor]().run(wt,task_spec(self.store,tid))
        self.store.event(tid,"executed",{"executor":executor,"ok":result.ok,"worktree":wt,"branch":branch})
        return {"worktree":wt,"branch":branch,"ok":result.ok,"detail":result.detail}
    def verify(self,tid,worktree,run_tests=True):
        self._guard(); self.store.transition(tid,"verifying")
        diff=check_diff(worktree,self.policy); tests=None
        cmd=laravel_test_command(worktree)
        if run_tests and cmd:
            tests=run_gate_command(worktree,cmd,self.policy.timeout_seconds)
        ok=diff["ok"] and (tests is None or tests["ok"])
        self.store.event(tid,"verified",{"diff":diff,"tests_ok":None if tests is None else tests["ok"]})
        self.store.transition(tid,"awaiting_review" if ok else "blocked")
        return {"ok":ok,"diff":diff,"tests":tests,"test_command":cmd}
    def approve_review(self,tid,summary):
        return self.store.approve(tid,"review",{"summary":summary})
    def draft_pr_command(self,tid,branch,title,body):
        """Builds (never silently runs) the ONLY publish command: a DRAFT PR."""
        return ["gh","pr","create","--draft","--head",branch,"--title",title,"--body",body]
    def publish_draft(self,tid,worktree,branch,title,summary,execute=False):
        self._guard()
        if not self.store.consume_approval(tid,"review",{"summary":summary}):
            raise PermissionError("No unused digest-bound review approval")
        cmd=self.draft_pr_command(tid,branch,title,summary)
        if not execute:
            self.store.event(tid,"draft_pr_dry_run",{"command":cmd}); return {"dry_run":True,"command":cmd}
        subprocess.run(["git","-C",worktree,"push","-u","origin",branch],check=True,capture_output=True,text=True)
        p=subprocess.run(cmd,cwd=worktree,capture_output=True,text=True)
        if p.returncode: raise RuntimeError(p.stderr)
        self.store.transition(tid,"draft_pr")
        self.store.event(tid,"draft_pr",{"url":p.stdout.strip()})
        return {"dry_run":False,"url":p.stdout.strip()}

def task_spec(store,tid): return store.get(tid)["spec"]
