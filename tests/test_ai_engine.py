
import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from app.ai_engine import classify, validate_analysis, retrieve_kb, draft_reply, CATEGORIES

class TestAI(unittest.TestCase):
    def test_billing(self):
        r=classify("I was charged twice, invoice #ORD1234 for $49")
        self.assertEqual(r["category"],"Billing"); self.assertEqual(r["department"],"Billing Team")
        self.assertIn("1234",r["entities"]["order_ids"])
    def test_refund_frustrated_high(self):
        r=classify("I want a refund, money back, third time, I am frustrated and angry")
        self.assertEqual(r["category"],"Refund Requests"); self.assertEqual(r["sentiment"],"Frustrated")
        self.assertIn(r["priority"],("High","Critical")); self.assertTrue(r["requires_human_approval"])
    def test_technical_critical(self):
        r=classify("URGENT: app crash error, not working for everyone, fix immediately")
        self.assertEqual(r["category"],"Technical Support"); self.assertEqual(r["priority"],"Critical")
    def test_account_arabic(self):
        r=classify("حسابي مقفول ومش قادر ادخل، كلمة السر مش شغالة")
        self.assertEqual(r["language"],"ar"); self.assertEqual(r["department"],"Account Team")
    def test_positive_general(self):
        r=classify("Thank you, great support! What are your opening hours?")
        self.assertEqual(r["sentiment"],"Positive")
    def test_validation_rejects_bad(self):
        with self.assertRaises(AssertionError):
            validate_analysis({"category":"Nope","sentiment":"Neutral","priority":"Low","entities":{},"department":"Billing Team"})
    def test_kb_grounding_and_no_invention(self):
        kb=[{"id":"1","title":"Refunds","category":"Refund Requests","content":"Refunds need agent approval."}]
        hits=retrieve_kb("refund please",kb); self.assertEqual(len(hits),1)
        d=draft_reply("refund",classify("refund please"),hits,"Sara")
        self.assertTrue(d["grounded_in_kb"]); self.assertTrue(d["requires_human_approval"])
        d2=draft_reply("xyzzy unknown policy?",classify("what is your secret policy?"),[],"Sara")
        self.assertFalse(d2["grounded_in_kb"]); self.assertIn("human",d2["draft"])
if __name__=="__main__": unittest.main()
