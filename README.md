# zerofactory — مصنع برمجيات بتكلفة صفرية

Local-first software factory that turns an **idea** into a professional Laravel product delivered as a **Draft Pull Request**: idea → PRD + clarifying questions → human approval → vertical-slice tasks → Laravel scaffold (RTL, roles, policies, tests) → executor (manual/Aider+Ollama/OpenHands-Docker) → repair loop → QA/security gates → preview + docs → Draft PR.
It never merges and never deploys. A human does both.

## Zero-cost by design
- Core: Python 3.11+ standard library only. No dependencies, no API keys, no cloud.
- State: SQLite on your machine.
- Default executor: Aider (Apache-2.0) + a local Ollama model (MIT), or manual editing.
- Optional executor: OpenHands (MIT) inside Docker only.
- Optional orchestration adapter: LangGraph (MIT) + SQLite checkpointer.

## Flow
`ready → planning → awaiting_spec_approval → implementing (git worktree) →
verifying (diff gates + Laravel/PHP tests) → awaiting_review → draft_pr → done`

Approvals are digest-bound and single-use: approving plan v1 does not approve plan v2,
and one approval cannot be replayed. A kill switch stops all execution.

## Quickstart: idea -> product
```bash
export PYTHONPATH=src
python -m zerofactory.cli idea "منصة حجز مواعيد عيادة أسنان" /path/to/laravel-app
python -m zerofactory.cli approve-prd <project>
python -m zerofactory.cli build <project>          # scaffold + docs + preview + slice tasks
python -m zerofactory.cli preview <project>        # static preview.html + serve command
python -m zerofactory.cli qa /path/to/laravel-app  # diff/secret/Laravel guards/lint/tests/tools
python -m zerofactory.cli report <project>
```
Then execute each slice task with the flow below (plan → approve-spec → execute →
verify/repair → approve-review → draft-pr).

## Quickstart: single task
```bash
export PYTHONPATH=src
python -m zerofactory.cli create "Fix null crash" "Guard null user in ProfileController" /path/to/laravel-app
python -m zerofactory.cli plan <task> "1) reproduce 2) guard 3) test"
python -m zerofactory.cli approve-spec <task> "1) reproduce 2) guard 3) test"
python -m zerofactory.cli execute <task> "1) reproduce 2) guard 3) test" --executor manual
python -m zerofactory.cli verify <task> <worktree>
python -m zerofactory.cli approve-review <task> "diff ok, tests green"
python -m zerofactory.cli draft-pr <task> <worktree> factory/<task> "Fix null crash" "diff ok, tests green"
# add --execute only when you want the branch pushed and the DRAFT PR created
python -m unittest discover -s tests -v
```

## Safety invariants (enforced in code, not just docs)
1. `auto_merge` / `auto_deploy` cannot be enabled; policy loading raises.
2. Output is a Draft PR only.
3. Every task runs in its own git worktree; main is never touched.
4. Diff gates: max files/lines, forbidden paths (`.env`, keys, `vendor/`), secret scan.
5. Deterministic tests (Laravel `php artisan test` auto-detected) before human review.
6. Append-only event log in SQLite: plans, approvals, executions, verifications.

See `docs/ARCHITECTURE.md` and `NOTICE.md` for sources, licenses, and research basis.

## Repository readiness
- CI: GitHub Actions (`.github/workflows/ci.yml`) runs the full test suite on
  Python 3.11 and 3.12 with zero installed dependencies.
- First real run: see `examples/laravel-task.md`.
- Security model: `SECURITY.md`. Contributing rules: `CONTRIBUTING.md`.

## Discovery → research → full-plan approval (v1.1)
```bash
python -m zerofactory.cli idea "منصة حجز عيادة أسنان" /path/to/laravel-app
python -m zerofactory.cli discover <project> --interactive   # 23 required questions + follow-ups
python -m zerofactory.cli research <project> --online        # competitors/design/GitHub, sourced; omit --online = offline patterns
python -m zerofactory.cli propose <project>                  # scored feature additions; --select key1,key2
python -m zerofactory.cli plan-full <project>                # answers+research+selected+slices+skills
python -m zerofactory.cli approve-plan <project>             # digest-bound, single-use FULL plan gate
python -m zerofactory.cli build-full <project>               # scaffold+docs+FULL_PLAN.md+skilled slice tasks
python -m zerofactory.cli skills                             # local professional skills registry
```
Execution slices carry mapped professional skills (Matt Pocock engineering,
Laravel/security/frontend-design/Arabic RTL/marketing) discovered from local
`SKILL.md` files (`ZEROFACTORY_SKILLS_DIRS` to add roots); executor prompts
embed the governing skill paths. Research never invents competitor facts:
offline mode is labelled unverified patterns; online findings carry URLs.

## One-person company lifecycle (v1.2)
```bash
python -m zerofactory.cli business-plan <project>
```
Adds the six business stages (discovery, demand validation, execution,
distribution, sales, support), an evidence score that refuses "validated"
without a recorded economic signal, service-first MVP experiments, specialist
agent roles with autonomy levels, and the model/tools/memory/skills contract
with a bounded act->check->feedback->improve loop. Agents prepare evidence and
drafts only: external sends, prices, publishing, merge and deploy stay human.
The full plan now embeds this lifecycle.

## Debate review, crews, evidence (v1.3, Nagdy-informed)
```bash
python -m zerofactory.cli crew review --risk security
```
Task-type routing with thinking effort and ready-made crews (implementation /
tests / review / ui), two-model debate review (main findings; challenger
confirms, refutes only with code evidence, or downgrades; P0/P1 blocks),
before/after evidence packs, and blind UI hill-climb rounds where a losing
fix is reverted. Local/manual lanes by default: zero cost, human commits.

## Coursera-informed agent operations (v1.4)
Checkpoints/resume/interrupts, local project-memory retrieval with citations,
least-privilege tool validation, injection/secret guardrails, retrieval and
grounding evaluation, traces/metrics, and signed human-approval payloads for
n8n-style workflows. See `docs/COURSERA_LEARNING.md`.
