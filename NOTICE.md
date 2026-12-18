# Sources, licenses, attribution

No third-party code is vendored in this repository. The core is original,
standard-library Python. The following open-source projects and research
informed the design; each remains under its own license when installed:

| Source | License | What we took (ideas/interfaces only) |
|---|---|---|
| LangGraph (langchain-ai/langgraph) | MIT | State-graph orchestration, checkpointing, human-in-the-loop interrupt pattern; optional adapter |
| Aider (Aider-AI/aider) | Apache-2.0 | Default local executor CLI; works with Ollama local models |
| Ollama (ollama/ollama) | MIT | Local model serving, zero egress, zero cost |
| OpenHands (OpenHands/OpenHands) | MIT | Optional Docker-sandboxed executor |
| SWE-agent (SWE-agent/SWE-agent) | MIT | Agent-Computer Interface design principles (constrained actions, concise feedback, guardrails) |
| Symphony (openai/symphony spec) | Apache-2.0 | Task state names: ready/implementing/verifying/human-review |
| addyosmani/factory | MIT | Operating policy: spec gate, independent verification, "merge never automated" |
| shipmill | MIT | Policy-as-code in one file; observe/propose/act autonomy levels |
| Machinist (owainlewis/machinist) | MIT | Job-runner pipeline + approval gate concept (auto-merge rejected) |
| awesome-software-factories (varun1505) | CC0-1.0 | Landscape survey of 90+ factories |

## Academic basis
- Yang et al., "SWE-agent: Agent-Computer Interfaces Enable Automated
  Software Engineering", NeurIPS 2024, arXiv:2405.15793 — interface design
  materially changes agent performance; constrain actions, guard early.
- Jimenez et al., "SWE-bench", ICLR 2024, arXiv:2310.06770 — evaluate on
  real issues with deterministic test outcomes (FAIL_TO_PASS / PASS_TO_PASS),
  which is why verification here is test-based, not opinion-based.
- Yao et al., "ReAct", ICLR 2023, arXiv:2210.03629 — interleaved
  reasoning/action/observation loop behind executor design.

## Reuse of Ahmed's existing repo
`Ahmeddakhli/software-factory` (public, no LICENSE file at inspection time,
commit 035fa62) is a substantial tested foundation: SQLite migrations,
WorkItem lifecycle with append-only events, digest-bound single-use
approvals, deny-always-wins policy, dispatch leases/fencing, verification
evidence, Draft PR handoff packages, local-first model routing.
Because it carries no license, **no code was copied**. Its proven concepts
were re-implemented cleanly at MVP scale here: digest-bound single-use
approvals, append-only events, policy invariants, Draft-PR-only output.
If Ahmed adds a license (e.g. MIT) to that repo, its mature modules
(policy resolver, dispatch, sandbox proofs) can be merged in wholesale.
