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

## Roadmap
1. LangGraph adapter with `interrupt()` gates mirroring spec/review approval.
2. Executor benchmark: Aider vs OpenHands on 10 real Laravel tasks
   (tests passed, diff size, human interventions) — SWE-bench style.
3. GitHub Issue intake (label → task) via `gh`, still Draft-PR-only.
4. Merge mature modules from Ahmeddakhli/software-factory after it gets a license.
5. Independent reviewer agent (read-only) as an extra gate, never a substitute for tests.
