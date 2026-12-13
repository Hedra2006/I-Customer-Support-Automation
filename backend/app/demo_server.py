"""Zero-dependency demo server (stdlib only) + dashboard UI.
Run: python3 -m app.demo_server 8080   (from backend/)
This is the verified runnable path when FastAPI/PostgreSQL are not installed.
It uses the exact same service layer as the FastAPI app."""
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from . import db, service
from .auth import require
from .dashboard_html import DASHBOARD_HTML

class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send_json(self,obj,code=200):
        b=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Access-Control-Allow-Headers","*")
        self.send_header("Access-Control-Allow-Methods","*"); self.end_headers(); self.wfile.write(b)
    def body(self):
        n=int(self.headers.get("Content-Length",0)); return json.loads(self.rfile.read(n) or b"{}")
    def headers_dict(self): return {k.lower():v for k,v in self.headers.items()}
    def do_OPTIONS(self): self.send_json({})
    def do_GET(self):
        u=urlparse(self.path); q={k:v[0] for k,v in parse_qs(u.query).items()}
        try:
            if u.path=="/":
                b=DASHBOARD_HTML.encode(); self.send_response(200)
                self.send_header("Content-Type","text/html; charset=utf-8"); self.end_headers(); self.wfile.write(b)
            elif u.path=="/health": self.send_json({"status":"ok","demo_mode":True})
            elif u.path=="/api/tickets":
                require(self.headers_dict()); self.send_json(service.list_tickets(q.get("q",""),q.get("status",""),q.get("category",""),q.get("priority",""),q.get("department","")))
            elif u.path.startswith("/api/tickets/"):
                require(self.headers_dict()); t=service.get_ticket(u.path.split("/")[-1])
                self.send_json(t or {"error":"not found"},200 if t else 404)
            elif u.path=="/api/analytics": require(self.headers_dict()); self.send_json(service.analytics())
            elif u.path=="/api/kb": self.send_json(db.rows("SELECT * FROM knowledge_base_articles ORDER BY category,title"))
            else: self.send_json({"error":"not found"},404)
        except PermissionError as e: self.send_json({"error":str(e)},401)
        except Exception as e: self.send_json({"error":str(e)},500)
    def do_POST(self):
        u=urlparse(self.path)
        try:
            data=self.body()
            if u.path in ("/api/messages","/api/webhooks/email") or u.path.startswith("/api/webhooks/n8n"):
                if "email" in u.path: data["source"]="email"
                self.send_json(service.create_ticket_from_message(
                    name=data.get("name",""),email=data.get("email"),message=data.get("message",""),
                    source=data.get("source","web"),external_id=data.get("external_id"),
                    telegram_id=data.get("telegram_id")),201)
            elif u.path=="/api/webhooks/telegram":
                m=data.get("message",{}); f=m.get("from",{})
                self.send_json(service.create_ticket_from_message(name=f.get("first_name","Telegram User"),
                    email=None,message=m.get("text",""),source="telegram",
                    external_id=str(m.get("message_id","")) or None,telegram_id=str(f.get("id","")) or None),201)
            elif u.path.startswith("/api/tickets/") and u.path.endswith("/approve-reply"):
                user=require(self.headers_dict())
                self.send_json(service.approve_draft(u.path.split("/")[3],edited_text=data.get("edited_text"),actor=user["actor"]))
            elif u.path=="/api/kb":
                require(self.headers_dict(),"supervisor"); kid=db.uid()
                db.execute("INSERT INTO knowledge_base_articles VALUES(?,?,?,?,?,?)",
                    (kid,data["title"],data["category"],data["content"],db.now(),db.now()))
                self.send_json(db.one("SELECT * FROM knowledge_base_articles WHERE id=?",(kid,)),201)
            else: self.send_json({"error":"not found"},404)
        except PermissionError as e: self.send_json({"error":str(e)},401)
        except service.ValidationError as e: self.send_json({"error":str(e)},422)
        except Exception as e: self.send_json({"error":str(e)},500)
    def do_PATCH(self):
        u=urlparse(self.path)
        try:
            user=require(self.headers_dict()); data=self.body()
            self.send_json(service.update_ticket(u.path.split("/")[-1],status=data.get("status"),
                department=data.get("department"),assigned_agent_id=data.get("assigned_agent_id"),actor=user["actor"]))
        except PermissionError as e: self.send_json({"error":str(e)},401)
        except service.ValidationError as e: self.send_json({"error":str(e)},422)

if __name__=="__main__":
    db.init_db(); port=int(sys.argv[1]) if len(sys.argv)>1 else 8080
    print(f"Demo dashboard: http://localhost:{port}  (token: demo-admin-token)")
    ThreadingHTTPServer(("0.0.0.0",port),H).serve_forever()
