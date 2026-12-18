from __future__ import annotations
import fnmatch, tomllib
from dataclasses import dataclass, field
from pathlib import Path

@dataclass(frozen=True)
class Policy:
    max_files: int = 20
    max_diff_lines: int = 800
    max_attempts: int = 2
    timeout_seconds: int = 1800
    forbidden: tuple[str, ...] = (".env*", "*.pem", "*.key", "id_rsa*", ".git/*", "vendor/*", "node_modules/*")
    allowed: tuple[str, ...] = ("**",)
    auto_merge: bool = False
    auto_deploy: bool = False
    draft_pr_only: bool = True

    def __post_init__(self):
        if self.auto_merge or self.auto_deploy or not self.draft_pr_only:
            raise ValueError("Policy invariant violated: merge/deploy are human-only, output is Draft PR only")

    @classmethod
    def load(cls, path: str | Path | None) -> "Policy":
        if not path: return cls()
        data = tomllib.loads(Path(path).read_text())
        f = data.get("factory", {})
        return cls(
            max_files=f.get("max_files", 20), max_diff_lines=f.get("max_diff_lines", 800),
            max_attempts=f.get("max_attempts", 2), timeout_seconds=f.get("timeout_seconds", 1800),
            forbidden=tuple(f.get("forbidden_paths", cls().forbidden)),
            allowed=tuple(f.get("allowed_paths", ["**"])),
            auto_merge=f.get("auto_merge", False), auto_deploy=f.get("auto_deploy", False),
            draft_pr_only=f.get("draft_pr_only", True))

    def path_allowed(self, path: str) -> bool:
        p = path.replace("\\", "/")
        if p.startswith("./"): p = p[2:]
        if any(fnmatch.fnmatch(p, pat) or fnmatch.fnmatch(Path(p).name, pat) for pat in self.forbidden):
            return False
        return any(fnmatch.fnmatch(p, pat) for pat in self.allowed)
