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

## v1.0 additions
| Source | License | What we took (ideas only, original code) |
|---|---|---|
| GitHub Spec Kit | MIT | constitution -> spec -> plan -> tasks flow |
| BMAD-METHOD | MIT | clarifying questions, role slicing |
| MetaGPT | MIT | SOP-style staged roles (ICLR 2024) |
| Ahmed Nagdy delegate-skills / guard-skills / review-skills / design-hillclimb (github.com/amElnagdy) | MIT | lane routing (plan strong / implement cheap / review strong), post-generation guard lenses re-targeted to Laravel, brief->structured result->human commits, UI hill-climb with revert |
| Laravel | MIT | target framework conventions; no framework code vendored |

Ahmed Dakhli explicitly authorized reuse of his own
`Ahmeddakhli/software-factory` (18 Dec 2026). Concepts re-implemented at
stdlib scale: deny-always-wins policy layering, dispatch leases with
monotonic fencing tokens, verification evidence rows, append-only events,
digest-bound single-use approvals. No wholesale code copy was needed.

## Video-informed business lifecycle (ideas only)
Omar Maher, "إزاي تبني شركة كاملة لوحدك بالـ AI؟" (YouTube, 2026):
https://youtu.be/2nf2X91wZNA — general concepts only, original code, no
transcript/text copied: six business stages, demand validation/economic
signal before scaling, service-first then product, specialist agent roles,
skills/connectors/plugins/memory, deterministic automation for fixed steps vs
agents for ambiguity, learn-how-to-learn feedback loop. Paid subscriptions,
auto-outreach/spam, broad connector access and autonomous selling were
rejected for zero-cost/human-gate policy. No public code repository by this
creator was verified; similarly named GitHub accounts were not attributed.

Ahmed Nagdy channel review (18 Dec 2026): Software Factory / Delegate Skills /
Debate Review (400 PR) / Magic Mix workflow / SaaS series / Spec-Kit videos and
MIT repos delegate-skills, guard-skills, review-skills, design-hillclimb
(basarai has no verified license: ideas only, no code). Adopted as original
code: crews + thinking-effort routing, debate review P0/P1/P2/Nitpick,
evidence-before/after, blind hill-climb tally. Rejected: paid subscription
fuel, auto-merge bots, WordPress/Clerk/Supabase stack (Laravel target).

## Coursera syllabi (concepts only)
Public official Coursera descriptions/syllabi for IBM Building AI Agents and
Agentic Workflows, IBM RAG and Agentic AI, Large Language Models for
Developers, and AI Automation Engineer with n8n were studied 18 Dec 2026.
No course text, code, quizzes, assignments, or certificates were copied or
completed. Concepts re-implemented originally: checkpoint/interrupt state,
tool allowlists/schema/approval, memory retrieval/citations, evaluation,
guardrails, traces, HITL approval payloads.
