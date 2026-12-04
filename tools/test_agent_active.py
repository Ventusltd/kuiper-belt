import unittest
import datetime as dt
import agent_active as a
class ActiveTests(unittest.TestCase):
    def test_exact_head(self):
        self.assertEqual(a.ci([{"head_sha":"b"*40,"conclusion":"success"}],"a"*40)["ci_status"],"unknown")
        self.assertEqual(a.ci([{"head_sha":"a"*40,"status":"in_progress"}],"a"*40)["ci_status"],"in_progress")
    def test_cap_and_unknown(self):
        s={"repository":"Ventusltd/satnav","branch":"main","commit":"f"*40,"files":[]}
        def get(p):
            if "/pulls?" in p: return [{"number":i,"updated_at":"2026-12-04T12:00:00Z","head":{"ref":"b"+str(i),"sha":str(i)*40,"repo":{"full_name":s["repository"]}}} for i in range(1,6)]
            if "/actions/runs?" in p: return {"workflow_runs":[]}
            return None
        d=a.collect([s],get,dt.datetime(2026,12,4,14,tzinfo=dt.timezone.utc))
        self.assertEqual(len(d["active_branches_and_prs"]),3)
        self.assertEqual(d["production_vs_dev"][s["repository"]]["production"]["status"],"unverified")
        out=a.render(d)
        self.assertLessEqual(len(out["ACTIVE.json"]),12000)
        self.assertLessEqual(len(out["ACTIVE.md"]),6000)
        self.assertIn(b"ACTIVE",a.inline(b"<main></main>",out))
    def test_rollback_unknown(self):
        self.assertEqual(a.production({"repository":"Ventusltd/gridatlas","commit":"a"*40},lambda _:None)["status"],"unverified")
