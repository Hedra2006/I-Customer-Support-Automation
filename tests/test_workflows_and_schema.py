
import json, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class TestWorkflows(unittest.TestCase):
    def test_eight_valid_n8n_workflows(self):
        files=sorted((ROOT/"n8n-workflows").glob("*.json")); self.assertEqual(len(files),8)
        for f in files:
            d=json.loads(f.read_text()); names={n["name"] for n in d["nodes"]}
            self.assertIn("Webhook",names); self.assertIn("Respond to Webhook",names)
            for src,conns in d["connections"].items():
                self.assertIn(src,names)
                for group in conns["main"]:
                    for c in group: self.assertIn(c["node"],names)
    def test_schema_tables(self):
        sql=(ROOT/"database/schema.sql").read_text()
        for t in ["customers","tickets","messages","departments","agents","ticket_assignments",
                  "ai_analysis_results","knowledge_base_articles","notifications","audit_logs"]:
            self.assertIn(f"CREATE TABLE {t}",sql)
    def test_no_secrets_committed(self):
        for p in [ROOT/".env.example",ROOT/"docker-compose.yml"]:
            self.assertNotIn("sk-",p.read_text())
if __name__=="__main__": unittest.main()
