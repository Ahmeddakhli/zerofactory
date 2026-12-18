"""Idea intake: deterministic, zero-cost PRD generation.

Inspired by GitHub Spec Kit (constitution -> spec -> plan -> tasks, MIT),
BMAD clarifying-question roles (MIT), and MetaGPT SOPs (MIT, ICLR 2024).
No third-party code is copied; templates here are original. An optional local
Ollama model may enrich wording, but the factory never depends on it: the
deterministic path always produces a reviewable PRD, so cost stays zero and
output stays reproducible.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict

DOMAINS = {
    "clinic": ("عيادة|clinic|dental|أسنان|طبي|doctor|حجز موعد|appointment", "Clinic booking & patient management"),
    "real_estate": ("عقار|real estate|property|شقة|فيلا|وحدات", "Real-estate listings & CRM"),
    "ecommerce": ("متجر|ecommerce|e-commerce|shop|منتج|سلة|checkout", "E-commerce store"),
    "booking": ("حجز|booking|reservation|فندق|hotel|موعد", "Booking & reservations"),
    "crm": ("crm|عملاء|leads|مبيعات|sales pipeline", "CRM & sales pipeline"),
    "education": ("تعليم|education|course|كورس|طلاب|مدرسة", "Education platform"),
    "restaurant": ("مطعم|restaurant|menu|طلبات أكل|delivery", "Restaurant ordering"),
}

DOMAIN_FEATURES = {
    "clinic": ["Doctor/service catalog", "Appointment booking with slot conflict prevention",
               "Patient records", "WhatsApp/email confirmation (queued)", "Admin schedule dashboard"],
    "real_estate": ["Property listings with search/filter", "Lead capture & assignment",
                    "Viewing appointments", "Owner/agent dashboard", "Image gallery management"],
    "ecommerce": ["Product catalog & search", "Cart & checkout", "Order management",
                  "Payment gateway integration point", "Admin inventory dashboard"],
    "booking": ["Resource/room catalog", "Availability calendar", "Reservation with conflict prevention",
                "Confirmation notifications (queued)", "Admin dashboard"],
    "crm": ["Lead pipeline stages", "Contact & activity timeline", "Follow-up reminders",
            "Role-based assignment", "Reports dashboard"],
    "education": ["Course catalog", "Enrollment", "Lessons & progress tracking",
                  "Instructor dashboard", "Student dashboard"],
    "restaurant": ["Menu management", "Cart & order placement", "Order status tracking",
                   "Delivery zones", "Kitchen/admin dashboard"],
    "generic": ["User registration & roles", "Core entity CRUD with validation",
                "Search & filtering", "Admin dashboard", "Notifications (queued)"],
}

CLARIFYING_QUESTIONS = [
    "Who are the user roles (admin, staff, customer) and what may each do?",
    "What is the single core transaction (booking, order, lead) the product must never lose?",
    "Arabic RTL only, English only, or bilingual?",
    "Which payment method, if any (cash, Paymob, Tabby/Tamara, bank transfer)?",
    "Which notifications matter (WhatsApp, email, SMS) and on which events?",
    "What existing data must be imported, and from where?",
    "What does success look like in 30 days (one measurable number)?",
]


@dataclass
class PRD:
    title: str
    idea: str
    domain: str
    summary: str
    roles: list[str] = field(default_factory=lambda: ["admin", "staff", "customer"])
    features: list[str] = field(default_factory=list)
    acceptance_criteria: list[str] = field(default_factory=list)
    non_goals: list[str] = field(default_factory=list)
    architecture: list[str] = field(default_factory=list)
    questions: list[str] = field(default_factory=lambda: list(CLARIFYING_QUESTIONS))
    answers: dict = field(default_factory=dict)
    rtl: bool = True

    def to_dict(self):
        return asdict(self)

    def to_markdown(self) -> str:
        f = "\n".join(f"- {x}" for x in self.features)
        ac = "\n".join(f"- [ ] {x}" for x in self.acceptance_criteria)
        ng = "\n".join(f"- {x}" for x in self.non_goals)
        ar = "\n".join(f"- {x}" for x in self.architecture)
        q = "\n".join(f"{i+1}. {x}" + (f"\n   - Answer: {self.answers[x]}" if x in self.answers else "")
                      for i, x in enumerate(self.questions))
        return f"""# PRD — {self.title}

## Idea
{self.idea}

## Summary
{self.summary}

## Domain
{self.domain} · RTL: {self.rtl} · Roles: {', '.join(self.roles)}

## Features (v1)
{f}

## Acceptance criteria
{ac}

## Non-goals (v1)
{ng}

## Architecture
{ar}

## Clarifying questions
{q}

## Constitution (non-negotiable)
- Human approves spec, architecture, preview, merge, and deploy. The factory never merges or deploys.
- Zero-cost default: local model, stdlib core, free CI. Paid services only by explicit owner decision.
- Every task: small vertical slice, deterministic tests, secret scan, Draft PR only.
- No price/salary/eligibility claims are invented by the factory.
"""


def detect_domain(idea: str) -> str:
    low = idea.lower()
    for name, (pattern, _label) in DOMAINS.items():
        if re.search(pattern, low):
            return name
    return "generic"


def title_from_idea(idea: str) -> str:
    words = re.findall(r"[\w\u0600-\u06FF]+", idea.strip())
    return " ".join(words[:6]).strip().title() or "Untitled Product"


def build_prd(idea: str, answers: dict | None = None, title: str | None = None) -> PRD:
    if not idea or not idea.strip():
        raise ValueError("idea must not be empty")
    domain = detect_domain(idea)
    label = DOMAINS.get(domain, ("", "Custom business application"))[1]
    rtl = bool(re.search(r"[\u0600-\u06FF]", idea))
    features = list(DOMAIN_FEATURES[domain])
    ac = [
        "A visitor can complete the core transaction end-to-end on mobile and desktop.",
        "Admin can manage all core entities behind authentication and role authorization.",
        "All forms validate server-side; invalid input never creates partial records.",
        "Feature tests cover the core transaction, authorization, and validation failures.",
        "No secrets in the repository; .env is never committed.",
        "Arabic RTL layout renders correctly with readable contrast" if rtl else "Layout is responsive and accessible (labels, focus, contrast).",
        "README, user guide, and deployment guide ship with the product.",
    ]
    return PRD(
        title=title or title_from_idea(idea),
        idea=idea.strip(),
        domain=domain,
        summary=f"{label} built as a Laravel application from the owner's idea, "
                f"delivered as reviewed vertical slices ending in a Draft PR.",
        features=features,
        acceptance_criteria=ac,
        non_goals=["Native mobile apps (responsive web first)",
                   "Auto-merge / auto-deploy (human-only, always)",
                   "Paid third-party services without explicit owner approval"],
        architecture=[
            "Laravel (PHP 8.2+), Blade + Tailwind-style utility CSS, MySQL/SQLite",
            "Auth + role policies; FormRequest validation; queued notifications",
            "Feature tests (PHPUnit/Pest if present) as deterministic verification",
            "Git worktree per task; Draft PR output; human merges and deploys",
        ],
        answers=answers or {},
        rtl=rtl,
    )
