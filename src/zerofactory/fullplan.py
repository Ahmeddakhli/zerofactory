"""Full plan: PRD + answers + research + selected proposals + skilled slices."""
from __future__ import annotations
from .planning import slice_prd
from .skills import skills_for_slice, prompt_block
from .business import business_plan, business_markdown

def build_full_plan(prd, answers, research, proposals, selected):
    slices=[]
    for s in slice_prd(prd):
        skills=skills_for_slice(s.key,s.title,s.goal)
        d=s.to_dict(); d["skills"]=skills; d["prompt"]=s.prompt(prd.title)+"\n\n"+prompt_block(skills)
        slices.append(d)
    for p in selected:
        skills=skills_for_slice("feature",p["title"],p["why"])
        slices.append({"key":"proposal-"+p["key"],"title":p["title"],"goal":p["why"],
          "acceptance":[p["title"]+" works end-to-end","Covered by feature test","Authorized by role policy"],
          "depends_on":["core-flow"],"files_hint":["app/","resources/views/","tests/Feature/"],
          "skills":skills,"prompt":f"Product: {prd.title}\nFeature: {p['title']}\nWhy: {p['why']}\n"+prompt_block(skills)})
    return {"title":prd.title,"prd":prd.to_dict(),"answers":answers,"research":research,
      "proposals":proposals,"selected_features":selected,"slices":slices,
      "architecture":prd.architecture,"qa_gates":["php artisan test","Pint/Larastan if installed",
        "composer audit","secret scan","diff gates","RTL/mobile preview","independent code-review skill"],
      "delivery":"Draft PR only; human approves preview, merge, deploy",
      "approval_required":"full-plan digest (single-use)",
      "business":business_plan(prd,answers,research)}

def plan_markdown(plan):
    sel="\n".join(f"- {p['title']} (score {p['score']}, {p['phase']})" for p in plan["selected_features"]) or "- none"
    tasks="\n".join(f"- [{s['key']}] {s['title']} — skills: {', '.join(x['name'] for x in s['skills'])}" for s in plan["slices"])
    patterns="\n".join(f"- {x['pattern']} ({x['source']})" for x in plan["research"].get("design_patterns",[]))
    sources="\n".join(f"- {x.get('title') or x.get('name')}: {x['url']}" for x in
        plan["research"].get("competitor_sources",[])+plan["research"].get("github_references",[])) or "- offline mode: no external sources claimed"
    answers="\n".join(f"- **{k}**: {v}" for k,v in plan["answers"].items())
    return f"""# Full Plan — {plan['title']}

## Discovery answers
{answers}

## Competitor/design research ({plan['research'].get('mode')})
{patterns}

### Sources
{sources}

## Selected feature additions
{sel}

## Execution slices + professional skills
{tasks}

## QA gates
"""+"\n".join(f"- {g}" for g in plan["qa_gates"])+f"""

## Delivery
{plan['delivery']}. Approval: {plan['approval_required']}.

{business_markdown(plan['business']) if plan.get('business') else ''}
"""
