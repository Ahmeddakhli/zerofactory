"""Product documentation generation: README, user guide, deployment, security."""
from __future__ import annotations

from pathlib import Path


def generate_docs(target: str | Path, prd, slices) -> dict:
    root = Path(target)
    (root / "docs").mkdir(parents=True, exist_ok=True)
    features = "\n".join(f"- {f}" for f in prd.features)
    tasks = "\n".join(f"- [ ] {s.title} (`{s.key}`)" for s in slices)
    files = {
        "README.md": f"""# {prd.title}

{prd.summary}

## Features
{features}

## Run locally (zero cost)
```bash
composer create-project laravel/laravel app   # if starting fresh (Laravel, MIT)
# apply this factory overlay, then:
cp .env.example .env && php artisan key:generate
php artisan migrate --seed
php artisan serve
php artisan test
```

## Factory delivery checklist
{tasks}

Built with zerofactory: human approved spec/preview; merge and deploy are human-only.
""",
        "docs/USER_GUIDE.md": f"""# User guide — {prd.title}

Roles: {', '.join(prd.roles)}.
1. Register/login. 2. Complete the core transaction from the home page.
3. Admins manage records from the dashboard; staff handle daily operations.
Mobile: layout is responsive; Arabic RTL is {'enabled' if prd.rtl else 'available via locale'}.
""",
        "docs/DEPLOYMENT.md": """# Deployment (human-only)

The factory never deploys. Owner checklist:
1. Review and merge the Draft PR yourself.
2. Provision PHP 8.2+, MySQL, HTTPS. Set production .env (never commit it).
3. `composer install --no-dev --optimize-autoloader`
4. `php artisan migrate --force && php artisan config:cache && php artisan route:cache`
5. Queue worker + scheduler via supervisor/cron. Backups before every release.
6. Smoke test core transaction; keep previous release for rollback.
""",
        "docs/SECURITY.md": """# Security

- Auth + role policies on every mutating route; FormRequest validation.
- No secrets in git; rotate any leaked key immediately.
- `composer audit` in CI; dependency updates reviewed by a human.
- Factory gates: secret scan, forbidden paths, Laravel guard scan, tests before review.
""",
        "PRD.md": prd.to_markdown(),
    }
    written = []
    for rel, content in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        written.append(rel)
    return {"written": written}
