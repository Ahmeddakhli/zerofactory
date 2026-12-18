"""One-person company lifecycle for a product idea.

Original deterministic implementation of general business concepts discussed
publicly (discovery, demand validation, MVP/service-first execution,
distribution, sales, support, agent roles, skills/connectors/memory and a
feedback learning loop). No third-party text or code is copied. The factory
only prepares evidence and drafts; a human approves every external send,
price, merge and deploy.
"""
from __future__ import annotations

STAGES = [
    ("discovery", "اكتشاف الفرصة", "مشكلة حقيقية ملموسة + شريحة واضحة + بدائل حالية"),
    ("validation", "التحقق من الطلب", "إشارة اقتصادية: مقابلة/استبيان/حجز/دفع مقدم قبل البناء الكبير"),
    ("execution", "التنفيذ", "MVP يركز على ألم واحد؛ خدمة يدوية بالوكلاء أولًا ثم منتج"),
    ("distribution", "التوزيع", "محتوى مفيد في قناة واحدة حيث يوجد العميل، بموافقة بشرية للنشر"),
    ("sales", "البيع", "ICP + إشارات شراء + تواصل مخصص بلا سبام وبلا إرسال تلقائي"),
    ("support", "الدعم والنمو", "قاعدة معرفة موثقة + متابعة + cross/up-sell مبني على الاستخدام"),
]

AGENT_ROLES = [
    {"role": "researcher", "job": "منافسون/تصميم/طلب بمصادر", "autonomy": "observe"},
    {"role": "planner", "job": "PRD ومهام ومعايير قبول", "autonomy": "propose"},
    {"role": "implementer", "job": "تنفيذ slice في worktree", "autonomy": "act-in-sandbox"},
    {"role": "reviewer", "job": "مراجعة مستقلة وQA", "autonomy": "observe"},
    {"role": "marketer", "job": "مسودات محتوى وتوزيع", "autonomy": "propose"},
    {"role": "sales", "job": "تأهيل leads ومسودات تواصل", "autonomy": "propose"},
    {"role": "support", "job": "ردود من قاعدة معرفة معتمدة", "autonomy": "propose"},
]

def _has(answers, *keys):
    return any(str(answers.get(k, "")).strip() and "answer " not in str(answers.get(k, ""))
               for k in keys)

def validation_score(answers: dict, research: dict | None = None) -> dict:
    """Evidence score 0-100. Deliberately refuses to call an idea validated
    without an economic signal recorded by the owner."""
    answers = answers or {}; research = research or {}
    signals = {
        "real_problem": _has(answers, "problem"),
        "audience": _has(answers, "audience"),
        "competitors_or_alternatives": _has(answers, "competitors") or bool(research.get("competitor_sources")),
        "willingness_to_pay": _has(answers, "pricing", "payments"),
        "success_metric": _has(answers, "success_metric"),
        "economic_signal": _has(answers, "economic_signal", "preorders", "paid_pilot"),
        "reachable_channel": _has(answers, "distribution_channel", "audience"),
    }
    weights = {"real_problem": 20, "audience": 15, "competitors_or_alternatives": 10,
               "willingness_to_pay": 15, "success_metric": 10,
               "economic_signal": 20, "reachable_channel": 10}
    score = sum(weights[k] for k, v in signals.items() if v)
    verdict = ("validated" if signals["economic_signal"] and score >= 70 else
               "promising-unvalidated" if score >= 50 else "discovery-needed")
    missing = [k for k, v in signals.items() if not v]
    return {"score": score, "verdict": verdict, "signals": signals, "missing": missing,
            "rule": "No full build claim without an economic signal; sell/validate before scaling."}

def business_plan(prd, answers: dict, research: dict | None = None) -> dict:
    answers = answers or {}
    validation = validation_score(answers, research)
    return {
        "title": prd.title,
        "validation": validation,
        "stages": [{"key": k, "name_ar": n, "exit_criterion": c,
                    "owner": "human approves; agents prepare evidence/drafts"}
                   for k, n, c in STAGES],
        "agent_roles": AGENT_ROLES,
        "agent_contract": {
            "model": "local/free by default; paid model only by explicit owner choice",
            "tools_connectors": "least-privilege, read-first, no credentials to executor, "
                                "no external send without human approval",
            "memory": "SQLite project answers/research/evidence; append-only events",
            "skills": "versioned local SKILL.md; review untrusted skills before use; "
                      "every failure proposes a skill update for human approval",
            "loop": "act -> deterministic check -> feedback -> improve skill/plan -> retry bounded",
        },
        "mvp_strategy": {
            "service_first": "Service first: run the outcome manually with agents for first customers; "
                             "productize only repeated, paid steps.",
            "one_pain": answers.get("core_transaction") or prd.idea,
            "validation_experiments": [
                "5 customer interviews about current workaround and cost",
                "short survey including price ranges and an open-text field",
                "clickable preview/landing with a reservation or paid-pilot ask",
                "record economic_signal answer before approving the full plan",
            ],
        },
        "distribution_sales_support": {
            "distribution": "one useful content channel first; drafts only, human publishes",
            "sales": "define ICP, find buying signals, personalized outreach drafts; no spam, no auto-send",
            "support": "approved knowledge base, onboarding checklist, feedback log, "
                       "cross/up-sell only from real usage history",
        },
        "human_gates": ["validation decision", "full plan", "preview", "external sends/prices",
                        "merge", "deploy"],
    }

def business_markdown(plan: dict) -> str:
    stages = "\n".join(f"- **{s['name_ar']}** ({s['key']}): {s['exit_criterion']}"
                       for s in plan["stages"])
    roles = "\n".join(f"- {r['role']}: {r['job']} [{r['autonomy']}]" for r in plan["agent_roles"])
    v = plan["validation"]
    return f"""# Business Lifecycle — {plan['title']}

Validation: **{v['score']}/100 — {v['verdict']}**; missing: {', '.join(v['missing']) or 'none'}.
{v['rule']}

## Six stages
{stages}

## Agent roles (specialist, supervised)
{roles}

## Agent contract
""" + "\n".join(f"- **{k}**: {val}" for k, val in plan["agent_contract"].items()) + f"""

## MVP / service-first
- {plan['mvp_strategy']['service_first']}
- One pain: {plan['mvp_strategy']['one_pain']}
""" + "\n".join(f"- Experiment: {x}" for x in plan["mvp_strategy"]["validation_experiments"]) + """

## Distribution / sales / support
""" + "\n".join(f"- **{k}**: {val}" for k, val in plan["distribution_sales_support"].items()) + """

Human gates: """ + ", ".join(plan["human_gates"]) + ".\n"
