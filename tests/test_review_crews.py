import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"src"))
from zerofactory.review import route_task, debate_review, evidence_pack, hillclimb_round
class TestReview(unittest.TestCase):
    def test_crew_routing_effort(self):
        self.assertEqual(route_task("review","security")["thinking_effort"],"high")
        self.assertIn("zero",route_task("ui")["cost"])
    def test_debate_refute_needs_evidence(self):
        f=[{"id":1,"severity":"P0","title":"auth bypass","file":"a.php","evidence":"no policy"},
           {"id":2,"severity":"P1","title":"n+1","file":"b.php","evidence":"loop"},
           {"id":3,"severity":"P2","title":"style","file":"c.php","evidence":"x"}]
        c=[{"id":1,"verdict":"refute","evidence":""},
           {"id":2,"verdict":"refute","evidence":"with() at b.php:12"},
           {"id":3,"verdict":"downgrade","new_severity":"Nitpick"}]
        r=debate_review(f,c); self.assertTrue(r["merge_blocked"])
        self.assertEqual(r["grouped"],{"P0":1,"P1":0,"P2":0,"Nitpick":1})
        self.assertIn("P0 (1)",r["comment"])
    def test_evidence_and_hillclimb(self):
        self.assertTrue(evidence_pack({"tests":3},{"tests":5})["complete"])
        self.assertEqual(hillclimb_round([6,6,7],[9,9,10])["action"],"keep")
        self.assertEqual(hillclimb_round([9,9],[6,7])["action"],"revert")
if __name__=="__main__": unittest.main()
