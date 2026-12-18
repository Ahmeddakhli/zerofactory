"""Debate review, crews, evidence pack and UI hill-climb tally.

Original implementation of general concepts from Ahmed Nagdy's MIT-licensed
delegate-skills / review-skills / guard-skills / design-hillclimb and his
public videos: route by task type with thinking effort, ready-made crews,
a main reviewer whose findings a challenger from another family confirms,
refutes with code evidence or downgrades, P0/P1/P2/Nitpick output, evidence
before/after, and reversible UI rounds judged blind. No code or text copied.
Zero-cost default: reviewers are local/manual lanes; paid models are an
explicit owner choice, never required. P0/P1 blocks merge (human anyway).
"""
from __future__ import annotations

CREWS = {
    "implementation": {"lanes": ["plan", "implement", "review"], "effort": "medium"},
    "tests": {"lanes": ["plan", "implement"], "effort": "high",
              "rule": "tests first; FAIL_TO_PASS + PASS_TO_PASS evidence"},
    "review": {"lanes": ["review", "review"], "effort": "high",
               "rule": "main reviewer + challenger from a different model family"},
    "ui": {"lanes": ["ui", "review"], "effort": "medium",
           "rule": "blind screenshot council; losing fix is reverted"},
}

SEVERITIES = ["P0", "P1", "P2", "Nitpick"]

def route_task(kind: str, risk: str = "normal") -> dict:
    crew = CREWS.get(kind, CREWS["implementation"])
    effort = "high" if risk in ("high", "security", "payments") else crew["effort"]
    return {"kind": kind, "crew": crew["lanes"], "thinking_effort": effort,
            "rule": crew.get("rule", "brief -> structured result -> human commits"),
            "cost": "zero by default (local/manual lanes)"}

def debate_review(findings: list[dict], challenger: list[dict]) -> dict:
    """findings: [{id,severity,title,file,evidence}]
    challenger: [{id,verdict: confirm|refute|downgrade,evidence,new_severity?}]
    A refutation without code evidence does not clear a finding."""
    by_id = {c["id"]: c for c in challenger}
    final = []
    for f in findings:
        c = by_id.get(f["id"], {})
        item = dict(f); item["challenger"] = c.get("verdict", "unreviewed")
        if c.get("verdict") == "refute" and c.get("evidence"):
            item["status"] = "refuted"
        elif c.get("verdict") == "downgrade" and c.get("new_severity") in SEVERITIES:
            item["severity"] = c["new_severity"]; item["status"] = "downgraded"
        else:
            item["status"] = "confirmed" if c.get("verdict") == "confirm" else "open"
        final.append(item)
    live = [f for f in final if f["status"] != "refuted"]
    grouped = {s: [f for f in live if f["severity"] == s] for s in SEVERITIES}
    blocking = grouped["P0"] + grouped["P1"]
    return {"findings": final, "grouped": {k: len(v) for k, v in grouped.items()},
            "blocking": blocking, "merge_blocked": bool(blocking),
            "comment": review_comment(grouped)}

def review_comment(grouped: dict) -> str:
    lines = ["## Debate review (main + challenger)"]
    for sev in SEVERITIES:
        lines.append(f"### {sev} ({len(grouped[sev])})")
        lines += [f"- {f['title']} — {f.get('file','')} — {f.get('evidence','')}"
                  for f in grouped[sev]] or ["- none"]
    lines.append("P0/P1 must be fixed or refuted with code evidence. Human merges.")
    return "\n".join(lines)

def evidence_pack(before: dict, after: dict) -> dict:
    """Before/after proof, not promises: tests, metrics, screenshots."""
    keys = sorted(set(before) | set(after))
    rows = [{"metric": k, "before": before.get(k), "after": after.get(k),
             "changed": before.get(k) != after.get(k)} for k in keys]
    return {"rows": rows, "complete": bool(before and after),
            "rule": "UI change needs screenshots; perf claim needs numbers; "
                    "bug fix needs failing-then-passing test"}

def hillclimb_round(scores_before: list[float], scores_after: list[float]) -> dict:
    """Blind council tally: keep the fix only if the median improves."""
    def median(xs):
        xs = sorted(xs); n = len(xs)
        return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2 if n else 0
    before, after = median(scores_before), median(scores_after)
    return {"median_before": before, "median_after": after,
            "keep": after > before, "action": "keep" if after > before else "revert"}
