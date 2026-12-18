# Example: first real Laravel task

Goal: prove the factory on a small, safe change before trusting it with bigger work.

1. Pick a tiny Laravel bug with an existing failing test (or add the test first, manually).
2. `create` the task pointing at the Laravel repo, `plan` it in 3 steps max.
3. Approve the exact plan text (digest-bound: editing the plan voids the approval).
4. Execute with `--executor manual` first time; try Aider + a local Ollama model second.
5. `verify` runs diff gates, secret scan, and `php artisan test` automatically.
6. Review the diff yourself, `approve-review`, then `draft-pr` (dry-run by default).
7. You merge. You deploy. The factory never does either.

Success criteria: Draft PR opened, tests green, no file outside the plan touched,
total cost 0 (local model, free CI minutes on GitHub Actions).
