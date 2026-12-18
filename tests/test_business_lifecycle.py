import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"src"))
from zerofactory.business import business_plan, validation_score, STAGES, AGENT_ROLES
from zerofactory.factory import Factory
from zerofactory.intake import build_prd

class TestBusiness(unittest.TestCase):
    def test_no_validation_without_economic_signal(self):
        a={"problem":"حجز ضائع","audience":"عيادات","competitors":"دفتر","pricing":"اشتراك",
           "success_metric":"20 حجز","distribution_channel":"واتساب"}
        v=validation_score(a); self.assertNotEqual(v["verdict"],"validated")
        self.assertIn("economic_signal",v["missing"])
        a["economic_signal"]="3 عيادات دفعت pilot"
        self.assertEqual(validation_score(a)["verdict"],"validated")
    def test_six_stages_roles_and_gates(self):
        plan=business_plan(build_prd("منصة حجز عيادة"),{"core_transaction":"حجز"})
        self.assertEqual(len(STAGES),6); self.assertEqual(len(plan["stages"]),6)
        self.assertTrue({"researcher","implementer","reviewer","sales","support"} <= {r["role"] for r in AGENT_ROLES})
        self.assertIn("external sends/prices",plan["human_gates"])
        self.assertIn("service",plan["mvp_strategy"]["service_first"].lower())
    def test_factory_business_plan_and_full_plan(self):
        with tempfile.TemporaryDirectory() as d:
            f=Factory(str(Path(d)/"f.db")); pid=f.idea("منصة حجز عيادة",d)["project"]
            out=f.business_project(pid)
            self.assertIn("Business Lifecycle",out["markdown"])
            self.assertEqual(out["business"]["validation"]["verdict"],"discovery-needed")
if __name__=="__main__": unittest.main()
