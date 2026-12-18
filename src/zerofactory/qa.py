"""QA/security gates. Deterministic first (SWE-bench contract), guards second.

Guard lenses adapted as original checklists from the guard-skills idea
(MIT, Ahmed Nagdy) re-targeted to Laravel: authorization, validation,
mass-assignment, N+1, migration safety. Optional tools (Pint, Larastan,
composer audit, gitleaks, semgrep) run only if already installed — zero cost,
no installs performed by the factory.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from .gates import check_diff, laravel_test_command, run_gate_command

LARAVEL_GUARDS = [
    ("mass_assignment", r"::create\(\s*\$request->all\(\)|->fill\(\s*\$request->all\(\)",
     "Mass assignment from raw request; use validated() + $fillable"),
    ("raw_sql_input", r"DB::raw\([^)]*\$|whereRaw\([^)]*\.\s*\$",
     "Possible raw SQL with interpolation; use bindings"),
    ("missing_auth_route", r"Route::(post|put|patch|delete)\([^)]*\)(?!.*auth)",
     "Mutating route without visible auth middleware (verify)"),
    ("dd_left", r"\b(dd|dump|var_dump)\s*\(", "Debug call left in code"),
    ("env_direct", r"\benv\(\s*['\"]", "env() outside config breaks config caching"),
]


def guard_scan(repo: str | Path) -> dict:
    root = Path(repo)
    findings = []
    for path in root.rglob("*.php"):
        if any(part in {"vendor", "node_modules", ".git"} for part in path.parts):
            continue
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        for name, pattern, advice in LARAVEL_GUARDS:
            if re.search(pattern, text):
                findings.append({"guard": name, "file": str(path.relative_to(root)), "advice": advice})
    blocking = [f for f in findings if f["guard"] in {"mass_assignment", "raw_sql_input", "dd_left"}]
    return {"ok": not blocking, "findings": findings, "blocking": blocking}


def optional_tools(repo: str | Path) -> list[dict]:
    root = Path(repo)
    candidates = [
        ("pint", ["vendor/bin/pint", "--test"], root / "vendor/bin/pint"),
        ("larastan", ["vendor/bin/phpstan", "analyse", "--no-progress"], root / "vendor/bin/phpstan"),
        ("composer-audit", ["composer", "audit", "--no-interaction"], root / "composer.json"),
        ("gitleaks", ["gitleaks", "detect", "--no-banner"], None),
        ("semgrep", ["semgrep", "--config", "auto", "--error", "--quiet"], None),
    ]
    results = []
    for name, cmd, marker in candidates:
        available = (marker.exists() if marker else shutil.which(cmd[0]) is not None)
        if not available:
            results.append({"tool": name, "status": "not_installed", "ok": None})
            continue
        try:
            r = run_gate_command(root, cmd, timeout=600)
            results.append({"tool": name, "status": "ran", "ok": r["ok"],
                            "stdout_tail": r["stdout_tail"][-1000:]})
        except (OSError, subprocess.TimeoutExpired) as exc:
            results.append({"tool": name, "status": f"error:{exc}", "ok": False})
    return results


def php_lint(repo: str | Path) -> dict:
    if not shutil.which("php"):
        return {"status": "php_not_installed", "ok": None, "checked": 0}
    root = Path(repo)
    files = [p for p in root.rglob("*.php")
             if not any(part in {"vendor", "node_modules", ".git"} for part in p.parts)]
    bad = []
    for p in files[:500]:
        r = subprocess.run(["php", "-l", str(p)], capture_output=True, text=True)
        if r.returncode != 0:
            bad.append({"file": str(p.relative_to(root)), "error": (r.stdout + r.stderr)[-500:]})
    return {"status": "ran", "ok": not bad, "checked": len(files), "bad": bad}


def run_qa(repo: str | Path, policy, run_tests: bool = True) -> dict:
    diff = check_diff(repo, policy)
    guards = guard_scan(repo)
    lint = php_lint(repo)
    tests = None
    cmd = laravel_test_command(repo)
    if run_tests and cmd:
        try:
            tests = run_gate_command(repo, cmd, policy.timeout_seconds)
        except (OSError, subprocess.TimeoutExpired) as exc:
            tests = {"ok": False, "error": str(exc)}
    tools = optional_tools(repo)
    hard = [diff["ok"], guards["ok"]]
    if lint["ok"] is not None:
        hard.append(lint["ok"])
    if tests is not None:
        hard.append(bool(tests.get("ok")))
    hard += [t["ok"] for t in tools if t["ok"] is not None]
    return {"ok": all(hard), "diff": diff, "guards": guards, "php_lint": lint,
            "tests": tests, "test_command": cmd, "tools": tools}
