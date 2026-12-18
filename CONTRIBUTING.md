# Contributing

Zero-cost is a hard constraint: no new runtime dependencies, no paid services,
no API keys in the core. Optional adapters (LangGraph, Aider, OpenHands) stay optional.

- Run tests before every PR: `PYTHONPATH=src python -m unittest discover -s tests -v`
- Keep the safety invariants in code, not only in docs.
- Credit sources and licenses in `NOTICE.md` when borrowing an idea or interface.
