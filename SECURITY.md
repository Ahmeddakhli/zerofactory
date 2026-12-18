# Security

- The factory runs locally, holds no API keys, and makes no network calls in its core.
- Approvals are digest-bound and single-use; a kill switch stops all execution.
- Diff gates block `.env`, private keys, `vendor/`, and secret-looking content.
- Output is a Draft PR only. `auto_merge` and `auto_deploy` cannot be enabled;
  policy loading raises an error if they are set.
- Report issues privately to the repository owner instead of opening a public issue
  with exploit details.
