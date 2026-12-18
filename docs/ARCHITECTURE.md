# Architecture

```
spec ─▶ plan ─▶ [SPEC GATE: human, digest-bound] ─▶ worktree ─▶ executor
                                                              (manual /
                                                               aider+ollama /
                                                               openhands-docker)
        verify: diff gates + secret scan + php artisan test
              ─▶ [REVIEW GATE: human, digest-bound] ─▶ DRAFT PR ─▶ human merges/deploys
```

## Why stdlib core instead of LangGraph-first
LangGraph is the recommended orchestration library (MIT, SQLite checkpointer,
`interrupt()` human gates) and is declared as an optional extra. But a
zero-cost factory must run on a fresh machine with no installs and no network.
The deterministic state machine here implements the same contract
(states, gates, checkpointed SQLite state, resume) with zero dependencies;
the LangGraph adapter can wrap `Factory` nodes later without changing gates.

## Cost model
| Layer | Choice | Cost |
|---|---|---|
| Orchestration/state | stdlib + SQLite (LangGraph optional) | 0 |
| Planning/execution model | Ollama local model | 0 (electricity only) |
| Executor | Aider / manual / OpenHands-Docker | 0 |
| CI/tests | local `php artisan test`; public-repo Actions standard runners | 0 |
| Publishing | `gh pr create --draft` | 0 |

Honest limit: zero cost means a smaller local model. The factory compensates
with small tasks, deterministic gates, and human approval — and stays
model-agnostic so a stronger model can be swapped in later without rebuild.

## v1.0 idea-to-product pipeline
idea -> intake PRD (deterministic, Arabic/English, domain templates) +
clarifying questions -> [PRD GATE] -> vertical slices -> Laravel scaffold
overlay + docs + preview -> per-slice worktree execution (lanes: plan /
implement / review / ui) -> repair loop (verify -> executor -> re-verify,
bounded, evidence rows, lease+fencing) -> QA gates (diff, secret, Laravel
guards, php -l, tests, Pint/Larastan/composer-audit/gitleaks/semgrep if
installed) -> [REVIEW GATE] -> Draft PR -> human merges/deploys.

## Roadmap
1. Executor benchmark: Aider vs OpenHands on 10 real Laravel tasks (SWE-bench style).
2. GitHub Issue intake (label -> task) via `gh`, still Draft-PR-only.
3. Debate review lane (two model families, evidence refutation, P0/P1/P2).
4. UI hill-climb rounds with screenshot scoring and revert.
5. LangGraph adapter with `interrupt()` gates mirroring approvals.

## v1.1 discovery pipeline
idea -> interactive discovery (23 required + content-triggered follow-ups,
completeness %) -> research adapters (public GitHub search + web search,
zero-cost/no keys, sourced URLs; honest offline-pattern fallback) ->
scored feature proposals (impact/confidence vs effort/risk, phase v1/v1.1/later,
owner-selectable) -> FULL PLAN (answers+research+selected+slices+skills+QA)
-> [FULL-PLAN GATE digest-bound single-use] -> build-full scaffold/docs/tasks
with professional skills mapped per slice -> per-slice execution -> Draft PR.
