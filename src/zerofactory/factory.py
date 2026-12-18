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


# --- v1.1: discovery -> research -> proposals -> FULL PLAN gate ----------
from .discovery import next_questions as _next_q, completeness as _complete, run_interactive as _run_interactive
from .research import research as _research
from .proposals import propose as _propose, select as _select
from .fullplan import build_full_plan as _build_full_plan, plan_markdown as _plan_md
from .skills import discover as _discover_skills

def _discover(self,pid,answers=None,interactive=False,input_fn=input,output_fn=print):
    self._guard(); saved=self.store.get_meta(pid,"answers",{}) or {}
    saved.update(answers or {})
    if interactive:
        out=_run_interactive(saved,input_fn,output_fn); saved=out["answers"]
    self.store.set_meta(pid,"answers",saved)
    prd=self._prd_of(pid); prd.answers=saved
    self.store.db.execute("UPDATE projects SET prd=? WHERE id=?",(_json.dumps(prd.to_dict(),ensure_ascii=False),pid));self.store.db.commit()
    return {"project":pid,"answers":saved,"completeness":_complete(saved),
            "next_questions":[q.to_dict() for q in _next_q(saved)]}
def _research_project(self,pid,online=False):
    self._guard(); prd=self._prd_of(pid); answers=self.store.get_meta(pid,"answers",{}) or {}
    result=_research(prd.domain,prd.idea,answers,online=online)
    self.store.set_meta(pid,"research",result); self.store.set_project_state(pid,"researched")
    return {"project":pid,"research":result}
def _propose_project(self,pid,selected_keys=None):
    self._guard(); prd=self._prd_of(pid); answers=self.store.get_meta(pid,"answers",{}) or {}
    research=self.store.get_meta(pid,"research") or self.research_project(pid)["research"]
    proposals=_propose(prd.domain,research,answers); selected=_select(proposals,selected_keys)
    self.store.set_meta(pid,"proposals",proposals);self.store.set_meta(pid,"selected_features",selected)
    return {"project":pid,"proposals":proposals,"selected_features":selected,
            "next":"review proposals, optionally select keys, then plan-full"}
def _plan_full(self,pid,selected_keys=None):
    self._guard(); answers=self.store.get_meta(pid,"answers",{}) or {}
    comp=_complete(answers)
    if not comp["ready_for_full_plan"]:
        raise PermissionError(f"Discovery incomplete {comp['percent']}%; missing {comp['missing']}")
    if self.store.get_meta(pid,"research") is None: self.research_project(pid)
    if selected_keys is not None or self.store.get_meta(pid,"proposals") is None:
        self.propose_project(pid,selected_keys)
    plan=_build_full_plan(self._prd_of(pid),answers,self.store.get_meta(pid,"research"),
        self.store.get_meta(pid,"proposals"),self.store.get_meta(pid,"selected_features"))
    self.store.set_meta(pid,"full_plan",plan);self.store.set_project_state(pid,"awaiting_full_plan_approval")
    return {"project":pid,"plan":plan,"markdown":_plan_md(plan),
            "next":"approve-plan (digest-bound), then build-full"}
def _approve_plan(self,pid):
    plan=self.store.get_meta(pid,"full_plan")
    if not plan: raise PermissionError("No full plan; run plan-full first")
    aid=self.store.approve(pid,"full-plan",{"plan":plan});self.store.set_project_state(pid,"full_plan_approved")
    return {"approval":aid,"project":pid}
def _build_full(self,pid,executor="manual",target=None):
    self._guard(); plan=self.store.get_meta(pid,"full_plan")
    if not plan: raise PermissionError("No full plan; run plan-full first")
    if not self.store.consume_approval(pid,"full-plan",{"plan":plan}):
        raise PermissionError("No unused digest-bound FULL PLAN approval")
    # reuse scaffold/docs via PRD approval internally is not assumed: scaffold directly
    prd=self._prd_of(pid); project=self.store.get_project(pid); dest=target or project["repo"]
    slices=_slice_prd(prd); scaf=_scaffold(dest,prd); docs=_generate_docs(dest,prd,slices)
    _Path(dest,"FULL_PLAN.md").write_text(_plan_md(plan))
    task_ids=[]
    for s in plan["slices"]:
        tid=self.store.create_task(s["title"],s["prompt"],project["repo"])
        self.store.event(tid,"slice",{"project":pid,"key":s["key"],"depends_on":s["depends_on"],
                                      "skills":[x["name"] for x in s["skills"]]})
        task_ids.append({"key":s["key"],"task":tid,"title":s["title"],"skills":[x["name"] for x in s["skills"]]})
    self.store.set_project_state(pid,"building")
    return {"project":pid,"scaffold":scaf,"docs":docs,"tasks":task_ids,
            "preview":str(_Path(dest)/"preview.html"),"full_plan":str(_Path(dest)/"FULL_PLAN.md"),
            "next":"execute slices in dependency order with mapped skills; verify/repair; Draft PR only"}
def _skills(self): return {"skills":sorted(_discover_skills().values(),key=lambda x:x["name"])}
for _n,_f in [("discover",_discover),("research_project",_research_project),("propose_project",_propose_project),
              ("plan_full",_plan_full),("approve_plan",_approve_plan),("build_full",_build_full),("skills",_skills)]:
    setattr(Factory,_n,_f)

from .business import business_plan as _business_plan, business_markdown as _business_md
def _business_project(self,pid):
    self._guard(); plan=_business_plan(self._prd_of(pid),self.store.get_meta(pid,"answers",{}) or {},
                                       self.store.get_meta(pid,"research"))
    self.store.set_meta(pid,"business_plan",plan)
    return {"project":pid,"business":plan,"markdown":_business_md(plan),
            "next":"record an economic_signal in discovery answers, then plan-full"}
Factory.business_project=_business_project

from .agentops import AgentOps as _AgentOps
def _agentops(self):
    if not hasattr(self,"_ops"):self._ops=_AgentOps(self.store)
    return self._ops
Factory.agentops=_agentops
