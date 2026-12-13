
import json, os, sys, tempfile, threading, unittest, urllib.request, urllib.error
from pathlib import Path
tmp=tempfile.mkdtemp(); os.environ["DEMO_DB_PATH"]=os.path.join(tmp,"test.db")
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from app import db, service
from app.demo_server import H
from http.server import ThreadingHTTPServer

class TestService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH=os.environ["DEMO_DB_PATH"]; db.init_db(seed=True)
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),H); cls.port=cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.server.shutdown()
    def req(self,method,path,body=None,token="demo-admin-token"):
        r=urllib.request.Request(f"http://127.0.0.1:{self.port}{path}",method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type":"application/json","Authorization":f"Bearer {token}"})
        try:
            with urllib.request.urlopen(r) as resp: return resp.status,json.load(resp)
        except urllib.error.HTTPError as e: return e.code,json.load(e)
    def test_seed_and_analytics(self):
        a=service.analytics(); self.assertGreaterEqual(a["total_tickets"],5); self.assertIn("by_category",a)
    def test_create_dedupe_approve_flow(self):
        payload={"name":"Test User","email":"test@example.com","message":"Please refund my payment, money back","source":"web","external_id":"ext-1"}
        s1,t1=self.req("POST","/api/messages",payload); self.assertEqual(s1,201)
        s2,t2=self.req("POST","/api/messages",payload); self.assertTrue(t2["duplicate"]); self.assertEqual(t1["id"],t2["id"])
        self.assertEqual(t1["category"],"Refund Requests")
        s3,t3=self.req("POST",f"/api/tickets/{t1['id']}/approve-reply",{"edited_text":"Approved reply from agent."})
        self.assertEqual(s3,200); self.assertEqual(t3["status"],"waiting_customer")
        self.assertTrue(any(m["body"]=="Approved reply from agent." for m in t3["messages"]))
    def test_auth_required(self):
        s,_=self.req("GET","/api/tickets",token="wrong"); self.assertEqual(s,401)
    def test_validation(self):
        s,_=self.req("POST","/api/messages",{"name":"","email":"bad","message":""}); self.assertEqual(s,422)
    def test_telegram_webhook(self):
        s,t=self.req("POST","/api/webhooks/telegram",{"message":{"message_id":99,"text":"app error not working","from":{"id":42,"first_name":"TG"}}})
        self.assertEqual(s,201); self.assertEqual(t["source"],"telegram")
    def test_status_update_and_search(self):
        _,ts=self.req("GET","/api/tickets?q=Sara"); self.assertTrue(ts)
        s,t=self.req("PATCH",f"/api/tickets/{ts[0]['id']}",{"status":"resolved"})
        self.assertEqual(s,200); self.assertEqual(t["status"],"resolved"); self.assertIsNotNone(t["resolved_at"])
if __name__=="__main__": unittest.main()
