"""Executor adapters. All optional, all zero-cost, none run without spec approval.
Aider (Apache-2.0) + Ollama (MIT) local model is the default path.
OpenHands (MIT) runs only inside Docker. Manual = human/agent edits the worktree."""
from __future__ import annotations
import json, shutil, subprocess, urllib.request
from dataclasses import dataclass

@dataclass
class Result:
    ok: bool; detail: str; command: list[str] | None = None

class ManualExecutor:
    name="manual"
    def run(self, worktree, spec): return Result(True,"Manual executor: edit the worktree, then run verify.")

class AiderExecutor:
    name="aider"
    def __init__(self, model="ollama/qwen2.5-coder:7b"): self.model=model
    def command(self, worktree, spec):
        return ["aider","--model",self.model,"--no-auto-commits","--yes-always","--message",spec]
    def run(self, worktree, spec):
        if not shutil.which("aider"): return Result(False,"aider not installed (pip install aider-chat)",self.command(worktree,spec))
        p=subprocess.run(self.command(worktree,spec),cwd=worktree,capture_output=True,text=True)
        return Result(p.returncode==0,(p.stdout+p.stderr)[-3000:],self.command(worktree,spec))

class OllamaPlanner:
    """Local-only planning via Ollama HTTP API. No egress, no cost."""
    name="ollama"
    def __init__(self, model="qwen2.5-coder:7b", host="http://localhost:11434"):
        self.model, self.host = model, host
    def plan(self, spec: str) -> str:
        body=json.dumps({"model":self.model,"stream":False,
            "prompt":f"Write a short implementation plan, files to touch, and tests for:\n{spec}"}).encode()
        req=urllib.request.Request(self.host+"/api/generate",data=body,headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=300) as r:
            return json.loads(r.read())["response"]

class OpenHandsExecutor:
    name="openhands"
    def __init__(self, image="docker.openhands.dev/openhands/openhands:latest"): self.image=image
    def command(self, worktree, spec):
        return ["docker","run","--rm","-v",f"{worktree}:/workspace:rw",
                "-e","SANDBOX_USER_ID=1000",self.image,
                "python","-m","openhands.core.main","-t",spec]
    def run(self, worktree, spec):
        if not shutil.which("docker"): return Result(False,"docker not installed",self.command(worktree,spec))
        p=subprocess.run(self.command(worktree,spec),capture_output=True,text=True)
        return Result(p.returncode==0,(p.stdout+p.stderr)[-3000:],self.command(worktree,spec))

EXECUTORS={"manual":ManualExecutor,"aider":AiderExecutor,"openhands":OpenHandsExecutor}
