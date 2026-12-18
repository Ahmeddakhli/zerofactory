"""PRD -> vertical-slice tasks with dependencies and acceptance criteria.

Idea borrowed from Spec Kit tasks + BMAD story slicing (both MIT); original
implementation. Small slices are the main quality lever with a local model.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict


@dataclass
class Slice:
    key: str
    title: str
    goal: str
    acceptance: list[str]
    depends_on: list[str] = field(default_factory=list)
    files_hint: list[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)

    def prompt(self, prd_title: str) -> str:
        ac = "\n".join(f"- {a}" for a in self.acceptance)
        files = ", ".join(self.files_hint) or "decide minimal files"
        return (f"Product: {prd_title}\nTask: {self.title}\nGoal: {self.goal}\n"
                f"Acceptance criteria:\n{ac}\nFiles hint: {files}\n"
                "Rules: smallest change that satisfies acceptance; add/extend feature tests; "
                "no secrets; no .env; do not touch vendor/ or node_modules/.")


def slice_prd(prd) -> list[Slice]:
    slices = [
        Slice("scaffold", "Project scaffold & auth roles",
              "Fresh Laravel app boots; admin/staff/customer roles exist; RTL layout shell renders.",
              ["php artisan test passes", "Login/logout works", "Role middleware blocks unauthorized admin routes"],
              [], ["routes/web.php", "app/Models/User.php", "resources/views/layouts/app.blade.php"]),
        Slice("core-model", "Core domain model & migrations",
              f"Database schema for {prd.domain} core entities with factories and seeders.",
              ["Migrations run up/down cleanly", "Factories create valid records", "Foreign keys enforce integrity"],
              ["scaffold"], ["database/migrations/", "app/Models/", "database/factories/"]),
        Slice("core-flow", "Core transaction flow",
              "The one transaction the product must never lose, end-to-end with validation.",
              ["Happy path feature test passes", "Invalid input rejected with errors, no partial record",
               "Conflict/duplicate case handled deterministically"],
              ["core-model"], ["app/Http/Controllers/", "app/Http/Requests/", "resources/views/"]),
        Slice("admin", "Admin dashboard",
              "Authenticated admin manages core entities with search/filter and pagination.",
              ["Only admin role can access", "CRUD validated server-side", "Empty states render"],
              ["core-flow"], ["app/Http/Controllers/Admin/", "resources/views/admin/"]),
        Slice("notifications", "Queued notifications",
              "Confirmation notifications on core events via queue (mail/log driver by default, zero cost).",
              ["Notification dispatched on core event (asserted in test)", "Failure does not break the transaction"],
              ["core-flow"], ["app/Notifications/", "app/Listeners/"]),
        Slice("polish-qa", "Polish, QA gates & docs",
              "Accessibility/RTL polish, Pint/Larastan/audit gates green, README + user + deployment guides.",
              ["QA gates pass or report exact blockers", "Preview page renders on mobile width",
               "Docs complete: README, USER_GUIDE, DEPLOYMENT"],
              ["admin", "notifications"], ["README.md", "docs/"]),
    ]
    for i, feature in enumerate(prd.features):
        slices.insert(3 + i, Slice(
            f"feature-{i+1}", feature,
            f"Deliver: {feature}",
            [f"{feature} works end-to-end", "Covered by a feature test", "Authorized by role policy"],
            ["core-flow"], ["app/", "resources/views/", "tests/Feature/"]))
    return slices
