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
        result=EXECUTORS[executor]().run(wt,task_spec(self.store,tid)+"\n\nApproved plan:\n"+plan_text)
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

# --- v1: idea -> product ---------------------------------------------------
import json as _json
from pathlib import Path as _Path
from .intake import build_prd as _build_prd, PRD as _PRD
from .planning import slice_prd as _slice_prd
from .scaffold import scaffold as _scaffold, preview_html as _preview_html
from .docsgen import generate_docs as _generate_docs
from .qa import run_qa as _run_qa

def _idea(self, idea_text, repo, title=None, answers=None):
    """Intake: idea -> PRD + clarifying questions. Human approves next."""
    self._guard()
    prd = _build_prd(idea_text, answers=answers, title=title)
    pid = self.store.create_project(prd.title, idea_text, _json.dumps(prd.to_dict(), ensure_ascii=False), repo)
    slices = _slice_prd(prd)
    return {"project": pid, "prd": prd.to_dict(), "questions": prd.questions,
            "tasks": [s.to_dict() for s in slices],
            "next": "approve the PRD digest, then build"}

def _prd_of(self, pid):
    data = _json.loads(self.store.get_project(pid)["prd"])
    return _PRD(**data)

def _approve_prd(self, pid):
    prd = self._prd_of(pid)
    aid = self.store.approve(pid, "prd", {"prd": prd.to_dict()})
    self.store.set_project_state(pid, "prd_approved")
    return {"approval": aid, "project": pid}

def _build(self, pid, executor="manual", target=None):
    """Approved PRD -> scaffold + docs + preview + one task per slice.
    Executor runs per slice only in worktrees (existing execute flow);
    scaffold/docs land in target for human review. Never merges/deploys."""
    self._guard()
    prd = self._prd_of(pid)
    if not self.store.consume_approval(pid, "prd", {"prd": prd.to_dict()}):
        raise PermissionError("No unused digest-bound PRD approval")
    project = self.store.get_project(pid)
    dest = target or project["repo"]
    slices = _slice_prd(prd)
    scaf = _scaffold(dest, prd)
    docs = _generate_docs(dest, prd, slices)
    task_ids = []
    for s in slices:
        tid = self.store.create_task(s.title, s.prompt(prd.title), project["repo"])
        self.store.event(tid, "slice", {"project": pid, "key": s.key, "depends_on": s.depends_on})
        task_ids.append({"key": s.key, "task": tid, "title": s.title})
    self.store.set_project_state(pid, "building")
    return {"project": pid, "scaffold": scaf, "docs": docs, "tasks": task_ids,
            "preview": str(_Path(dest) / "preview.html"),
            "next": "execute slices in dependency order, verify, approve review, draft-pr"}

def _qa(self, repo, run_tests=True):
    return _run_qa(repo, self.policy, run_tests=run_tests)

def _repair(self, tid, worktree, executor="manual"):
    """Verify -> feed failures back to executor -> re-verify, bounded by
    policy.max_attempts, then escalate blocked with evidence."""
    self._guard()
    fencing = self.store.acquire_lease(tid, "factory")
    try:
        attempts = []
        for _ in range(max(1, self.policy.max_attempts)):
            result = self.verify(tid, worktree, run_tests=True)
            self.store.add_evidence(tid, "verify", result)
            attempts.append(result["ok"])
            if result["ok"]:
                return {"ok": True, "attempts": attempts, "verify": result}
            n = self.store.bump_attempt(tid)
            if n >= self.policy.max_attempts:
                break
            # back to implementing for the repair round
            try:
                self.store.transition(tid, "implementing")
            except ValueError:
                self.store.transition(tid, "ready"); self.store.transition(tid, "planning")
                self.store.transition(tid, "awaiting_spec_approval"); self.store.transition(tid, "implementing")
            failure = _json.dumps(result, ensure_ascii=False, default=str)[-3000:]
            prompt = f"Fix these verification failures, smallest change, keep tests green:\n{failure}"
            r = EXECUTORS[executor]().run(worktree, prompt)
            self.store.event(tid, "repair", {"attempt": n, "executor": executor, "ok": r.ok})
            if executor == "manual":
                return {"ok": False, "attempts": attempts, "verify": result,
                        "next": "manual repair needed: edit worktree, run repair again"}
        return {"ok": False, "attempts": attempts, "escalated": True,
                "next": "human decision: widen policy, split task, or cancel"}
    finally:
        self.store.release_lease(tid, "factory")

def _preview(self, pid, out=None):
    prd = self._prd_of(pid)
    dest = _Path(out) if out else _Path(self.store.get_project(pid)["repo"]) / "preview.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(_preview_html(prd))
    return {"preview": str(dest),
            "serve": f"python3 -m http.server --directory {dest.parent} 8000"}

def _report(self, pid=None):
    lines = []
    projects = [self.store.get_project(pid)] if pid else self.store.list_projects()
    for p in projects:
        lines.append(f"Project {p['id']} — {p['title']} [{p['state']}] repo={p['repo']}")
    for t in self.store.list_tasks():
        lines.append(f"  Task {t['id']} [{t['state']}] attempts={t['attempts']} {t['title']}")
    lines.append("Merge/deploy: human-only. Output: Draft PR only. Cost: zero by default.")
    return {"report": "\n".join(lines)}

for _name, _fn in [("idea", _idea), ("_prd_of", _prd_of), ("approve_prd", _approve_prd),
                   ("build", _build), ("qa", _qa), ("repair", _repair),
                   ("preview", _preview), ("report", _report)]:
    setattr(Factory, _name, _fn)
