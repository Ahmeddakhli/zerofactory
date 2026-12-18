"""Professional skills registry: discover local SKILL.md files, map tasks.

Skills are instructions, not code execution. The factory records which skill
governs each slice and embeds its path in the executor prompt, so a local
model/manual executor follows professional playbooks (Matt Pocock engineering,
Laravel, frontend-design, marketing) without any paid service.
"""
from __future__ import annotations
import os, re
from pathlib import Path

BUILTIN={
 "grill-with-docs":"Discovery questioning + domain docs (Matt Pocock)",
 "domain-modeling":"Domain language, entities, invariants (Matt Pocock)",
 "codebase-design":"Architecture and module boundaries (Matt Pocock)",
 "to-spec":"Spec/PRD writing (Matt Pocock)","to-tickets":"Vertical-slice tickets (Matt Pocock)",
 "implement":"Implementation workflow (Matt Pocock)","tdd":"Test-driven development (Matt Pocock)",
 "diagnosing-bugs":"Systematic debugging (Matt Pocock)","code-review":"Pre-merge review (Matt Pocock)",
 "api-and-interface-design":"API/interface design","security-and-hardening":"Security hardening",
 "performance-optimization":"Performance","frontend-design":"Professional UI design",
 "arabic-rtl-executive-ui":"Arabic RTL executive UI","deploying-to-cloud":"Laravel deployment",
 "mk-copywriting":"Marketing copy","mk-cro":"Conversion optimization","mk-seo-audit":"SEO",
 "mk-pricing":"Pricing","mk-onboarding":"Onboarding","observability-and-instrumentation":"Observability",
}
SLICE_SKILLS={
 "scaffold":["codebase-design","implement","tdd"],"core-model":["domain-modeling","implement","tdd"],
 "core-flow":["implement","tdd","security-and-hardening"],"admin":["frontend-design","arabic-rtl-executive-ui","implement"],
 "notifications":["implement","observability-and-instrumentation"],
 "polish-qa":["code-review","diagnosing-bugs","performance-optimization","mk-copywriting"],
}
KEYWORD_SKILLS=[(r"api|واجهة","api-and-interface-design"),(r"دفع|payment|checkout","security-and-hardening"),
 (r"بحث|search|seo","mk-seo-audit"),(r"سعر|pricing|اشتراك","mk-pricing"),
 (r"واجهة|تصميم|ui|dashboard|لوحة","frontend-design"),(r"عربي|rtl","arabic-rtl-executive-ui"),
 (r"تسويق|marketing|تحويل","mk-cro"),(r"نشر|deploy|استضافة","deploying-to-cloud")]

def default_roots():
    roots=[Path.home()/"workspace/custom-skills",Path("/opt/muse/skills")]
    extra=os.environ.get("ZEROFACTORY_SKILLS_DIRS","")
    return [Path(p) for p in extra.split(":") if p]+roots

def discover(roots=None):
    found={}
    for root in (roots or default_roots()):
        if not Path(root).exists(): continue
        for f in Path(root).glob("*/SKILL.md"):
            name=f.parent.name
            if name in found: continue
            text=f.read_text(errors="ignore")[:2000]
            m=re.search(r"description:\s*(.+)",text)
            found[name]={"name":name,"path":str(f),"description":(m.group(1).strip() if m else BUILTIN.get(name,""))}
    for name,desc in BUILTIN.items():
        found.setdefault(name,{"name":name,"path":None,"description":desc,"builtin_reference":True})
    return found

def skills_for_slice(key,title="",goal="",registry=None):
    names=list(SLICE_SKILLS.get(key,["implement","tdd"]))
    text=(title+" "+goal).lower()
    for pattern,name in KEYWORD_SKILLS:
        if re.search(pattern,text) and name not in names: names.append(name)
    reg=registry if registry is not None else discover()
    return [reg.get(n,{"name":n,"path":None,"description":BUILTIN.get(n,"")}) for n in names]

def prompt_block(skills):
    lines=["Professional skills governing this task (read and follow before coding):"]
    for s in skills: lines.append(f"- {s['name']}: {s.get('description','')}"+(f" [{s['path']}]" if s.get("path") else ""))
    return "\n".join(lines)
