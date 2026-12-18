import json, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from zerofactory.factory import Factory
from zerofactory.discovery import QUESTIONS, completeness, run_interactive, next_questions
from zerofactory.research import research, github_repos, web_results
from zerofactory.proposals import propose, select
from zerofactory.skills import discover, skills_for_slice

def full_answers():
    return {q.key: f"answer {q.key}" for q in QUESTIONS}

def git_repo(d):
    subprocess.run(["git","init","-q","-b","main",d],check=True)
    subprocess.run(["git","-C",d,"config","user.email","t@t"],check=True)
    subprocess.run(["git","-C",d,"config","user.name","t"],check=True)
    Path(d,"README.md").write_text("hi\n")
    subprocess.run(["git","-C",d,"add","."],check=True)
    subprocess.run(["git","-C",d,"commit","-qm","init"],check=True)

class TestDiscoveryResearchPlan(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.repo=str(Path(self.tmp.name)/"app")
        git_repo(self.repo); self.f=Factory(str(Path(self.tmp.name)/"f.db"))
    def tearDown(self): self.tmp.cleanup()

    def test_interactive_asks_all_and_followup(self):
        answers=full_answers(); answers["payments"]="Paymob بطاقة"; answers["notifications"]="واتساب"
        pending=[q.key for q in next_questions({k:v for k,v in answers.items() if k in ("payments","notifications")})]
        self.assertIn("payment_gateway_details",pending); self.assertIn("whatsapp_details",pending)
        vals=iter(["x"]*40)
        out=run_interactive({},input_fn=lambda prompt="":next(vals),output_fn=lambda *a:None)
        self.assertEqual(out["completeness"]["percent"],100)

    def test_research_offline_honest_and_online_sources(self):
        off=research("clinic","عيادة",{},online=False)
        self.assertEqual(off["mode"],"offline"); self.assertFalse(off["design_patterns"][0]["verified"])
        def fake(url):
            if "api.github.com" in url:
                return json.dumps({"items":[{"full_name":"a/b","html_url":"https://github.com/a/b",
                    "stargazers_count":10,"description":"clinic","license":{"spdx_id":"MIT"}}]})
            return '<a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com">Competitor</a>'
        on=research("clinic","عيادة",{"competitors":"Vezeeta, Doctolib"},online=True,fetcher=fake)
        self.assertEqual(on["mode"],"online"); self.assertEqual(on["known_competitors_from_owner"],["Vezeeta","Doctolib"])
        self.assertEqual(on["github_references"][0]["license"],"MIT")
        self.assertEqual(on["competitor_sources"][0]["url"],"https://example.com")
        bad=research("clinic","x",{},online=True,fetcher=lambda u:(_ for _ in ()).throw(OSError("down")))
        self.assertEqual(bad["mode"],"online-failed-offline-fallback")

    def test_proposals_scored_and_selectable(self):
        props=propose("clinic",answers={"features_must":"تأكيد واتساب"})
        self.assertTrue(all(props[i]["score"]>=props[i+1]["score"] for i in range(len(props)-1)))
        self.assertTrue(select(props,["queue"]))
        self.assertTrue(all(p["score"]>=4 for p in select(props)))

    def test_skills_registry_and_mapping(self):
        with tempfile.TemporaryDirectory() as d:
            skill=Path(d)/"tdd"; skill.mkdir(); (skill/"SKILL.md").write_text("---\ndescription: Test first\n---\n")
            reg=discover([Path(d)]); self.assertEqual(reg["tdd"]["description"],"Test first")
        names=[s["name"] for s in skills_for_slice("admin","Admin dashboard عربي")]
        self.assertIn("frontend-design",names); self.assertIn("arabic-rtl-executive-ui",names)

    def test_full_plan_gate_end_to_end(self):
        pid=self.f.idea("منصة حجز عيادة أسنان",self.repo)["project"]
        with self.assertRaises(PermissionError): self.f.plan_full(pid)
        self.f.discover(pid,full_answers())
        self.f.research_project(pid,online=False)
        proposed=self.f.propose_project(pid,["whatsapp-confirmation","queue"])
        self.assertEqual(len(proposed["selected_features"]),2)
        planned=self.f.plan_full(pid)
        self.assertIn("Professional skills",planned["markdown"] if "Professional" in planned["markdown"] else planned["plan"]["slices"][0]["prompt"])
        self.assertTrue(any(s["key"]=="proposal-queue" for s in planned["plan"]["slices"]))
        with self.assertRaises(PermissionError): self.f.build_full(pid)
        self.f.approve_plan(pid); built=self.f.build_full(pid)
        self.assertTrue(Path(built["full_plan"]).exists())
        self.assertTrue(any("tdd" in t["skills"] for t in built["tasks"]))
        with self.assertRaises(PermissionError): self.f.build_full(pid)  # single-use

if __name__=="__main__": unittest.main()
