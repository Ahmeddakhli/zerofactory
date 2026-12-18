from __future__ import annotations
import re, subprocess
from pathlib import Path
from .policy import Policy

SECRET_PATTERNS = [r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----",
                   r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]",
                   r"gh[pousr]_[A-Za-z0-9]{20,}", r"sk-[A-Za-z0-9]{20,}"]

def changed_files(repo: str | Path) -> list[str]:
    out = subprocess.run(["git","-C",str(repo),"status","--porcelain"],capture_output=True,text=True)
    return [line[3:].split(" -> ")[-1] for line in out.stdout.splitlines() if line.strip()]

def diff_text(repo) -> str:
    tracked = subprocess.run(["git","-C",str(repo),"diff","HEAD"],capture_output=True,text=True).stdout
    untracked = subprocess.run(["git","-C",str(repo),"ls-files","--others","--exclude-standard"],
                               capture_output=True,text=True).stdout.splitlines()
    extra = []
    for f in untracked:
        p = Path(repo)/f
        if p.is_file() and p.stat().st_size < 1_000_000:
            try: extra.append(p.read_text(errors="ignore"))
            except OSError: pass
    return tracked + "\n".join(extra)

def check_diff(repo, policy: Policy) -> dict:
    files = changed_files(repo); diff = diff_text(repo)
    lines = sum(1 for l in diff.splitlines() if l.startswith(("+","-")) and not l.startswith(("+++","---")))
    violations = []
    if len(files) > policy.max_files: violations.append(f"too many files: {len(files)}>{policy.max_files}")
    if lines > policy.max_diff_lines: violations.append(f"diff too large: {lines}>{policy.max_diff_lines}")
    bad = [f for f in files if not policy.path_allowed(f)]
    if bad: violations.append(f"forbidden paths: {bad}")
    if any(re.search(p, diff) for p in SECRET_PATTERNS): violations.append("possible secret in diff")
    return {"ok": not violations, "files": files, "diff_lines": lines, "violations": violations}

def laravel_test_command(repo) -> list[str] | None:
    r = Path(repo)
    if (r/"artisan").exists():
        if (r/"vendor/bin/pest").exists(): return ["php","artisan","test"]
        return ["php","artisan","test"]
    if (r/"phpunit.xml").exists() or (r/"phpunit.xml.dist").exists():
        return ["vendor/bin/phpunit"]
    if (r/"composer.json").exists(): return ["composer","test"]
    return None

def run_gate_command(repo, cmd, timeout=1800) -> dict:
    p = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, timeout=timeout)
    return {"ok": p.returncode==0, "returncode": p.returncode,
            "stdout_tail": p.stdout[-4000:], "stderr_tail": p.stderr[-2000:]}
