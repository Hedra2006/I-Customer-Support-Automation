"""SQLite demo database mirroring database/schema.sql (PostgreSQL).
Set DATABASE_URL=postgresql://... in production and use schema.sql; the
service layer only depends on the functions in this module."""
from __future__ import annotations
import hashlib, json, os, sqlite3, threading, uuid
from datetime import datetime, timezone

DB_PATH=os.getenv("DEMO_DB_PATH", os.path.join(os.path.dirname(__file__),"..","demo.db"))
_lock=threading.Lock()
def now(): return datetime.now(timezone.utc).isoformat()
def uid(): return str(uuid.uuid4())
def connect():
    c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row; c.execute("PRAGMA foreign_keys=ON"); return c

SCHEMA="""
CREATE TABLE IF NOT EXISTS departments(id TEXT PRIMARY KEY,name TEXT UNIQUE NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS agents(id TEXT PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,role TEXT NOT NULL CHECK(role IN ('admin','supervisor','agent')),department_id TEXT REFERENCES departments(id),password_hash TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS customers(id TEXT PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE,phone TEXT,telegram_id TEXT UNIQUE,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY,customer_id TEXT NOT NULL REFERENCES customers(id),subject TEXT NOT NULL,category TEXT NOT NULL,priority TEXT NOT NULL,sentiment TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','in_progress','waiting_customer','resolved','closed')),department TEXT NOT NULL,assigned_agent_id TEXT REFERENCES agents(id),source TEXT NOT NULL,external_id TEXT UNIQUE,idempotency_key TEXT UNIQUE,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,resolved_at TEXT);
CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY,ticket_id TEXT NOT NULL REFERENCES tickets(id),sender_type TEXT NOT NULL CHECK(sender_type IN ('customer','agent','ai_draft','system')),body TEXT NOT NULL,approved INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ticket_assignments(id TEXT PRIMARY KEY,ticket_id TEXT NOT NULL REFERENCES tickets(id),agent_id TEXT REFERENCES agents(id),department TEXT NOT NULL,reason TEXT,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ai_analysis_results(id TEXT PRIMARY KEY,ticket_id TEXT NOT NULL REFERENCES tickets(id),intent TEXT,category TEXT,sentiment TEXT,priority TEXT,language TEXT,entities_json TEXT,summary TEXT,confidence REAL,mode TEXT,raw_json TEXT,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS knowledge_base_articles(id TEXT PRIMARY KEY,title TEXT NOT NULL,category TEXT NOT NULL,content TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notifications(id TEXT PRIMARY KEY,ticket_id TEXT REFERENCES tickets(id),channel TEXT NOT NULL,recipient TEXT NOT NULL,body TEXT NOT NULL,status TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_logs(id TEXT PRIMARY KEY,actor TEXT NOT NULL,action TEXT NOT NULL,entity TEXT NOT NULL,entity_id TEXT,details_json TEXT,created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status);
CREATE INDEX IF NOT EXISTS idx_tickets_priority ON tickets(priority);
CREATE INDEX IF NOT EXISTS idx_tickets_category ON tickets(category);
CREATE INDEX IF NOT EXISTS idx_messages_ticket ON messages(ticket_id);
"""
DEPARTMENTS=["Billing Team","Technical Support","Account Team","General Support","Human Supervisor"]
KB=[
 ("How refunds work","Refund Requests","Refund requests are reviewed by the Billing Team. If approved, refunds go to the original payment method. An agent must approve every refund before it is processed."),
 ("Resetting your password","Account Issues","Use 'Forgot password' on the sign-in page. The reset link expires after 30 minutes. If your account is locked, the Account Team can unlock it after identity verification."),
 ("Fixing app errors","Technical Support","Restart the app and update to the latest version. If the error continues, send a screenshot and the exact error message to Technical Support."),
 ("Understanding your invoice","Billing","Invoices are issued monthly and list plan, taxes and usage. Billing disputes are reviewed by the Billing Team before any adjustment."),
 ("سياسة الاسترداد","Refund Requests","طلبات الاسترداد يراجعها فريق الفوترة، ولا يتم تنفيذ أي استرداد إلا بعد موافقة موظف مختص."),
]
DEMO=[("Sara Ahmed","sara@example.com","I was charged twice for my subscription, invoice #ORD1234, please help","web"),
("Omar Khaled","omar@example.com","The app crashes with an error every time I open reports, it is not working","web"),
("Mona Ali","mona@example.com","I want a refund, money back please, this is the third time I ask, I am frustrated","email"),
("John Smith","john@example.com","Thank you, great support! How do I change my plan?","web"),
("Laila Hassan","laila@example.com","حسابي مقفول ومش قادر ادخل، كلمة السر مش شغالة","telegram")]

def hash_pw(p): return hashlib.sha256(("demo-salt:"+p).encode()).hexdigest()
def init_db(seed=True):
    with _lock, connect() as c:
        c.executescript(SCHEMA)
        for d in DEPARTMENTS: c.execute("INSERT OR IGNORE INTO departments VALUES(?,?,?)",(uid(),d,now()))
        if seed and c.execute("SELECT COUNT(*) FROM knowledge_base_articles").fetchone()[0]==0:
            for t,cat,body in KB: c.execute("INSERT INTO knowledge_base_articles VALUES(?,?,?,?,?,?)",(uid(),t,cat,body,now(),now()))
            c.execute("INSERT OR IGNORE INTO agents VALUES(?,?,?,?,?,?,?)",(uid(),"Demo Admin","admin@example.com","admin",None,hash_pw("admin123"),now()))
            c.execute("INSERT OR IGNORE INTO agents VALUES(?,?,?,?,?,?,?)",(uid(),"Demo Agent","agent@example.com","agent",None,hash_pw("agent123"),now()))
    if seed:
        from .service import create_ticket_from_message
        with connect() as c: empty=c.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]==0
        if empty:
            for name,email,msg,src in DEMO:
                create_ticket_from_message(name=name,email=email,message=msg,source=src,seed=True)

def rows(sql,params=()):
    with connect() as c: return [dict(r) for r in c.execute(sql,params)]
def one(sql,params=()):
    r=rows(sql,params); return r[0] if r else None
def execute(sql,params=()):
    with _lock, connect() as c: c.execute(sql,params)
def audit(actor,action,entity,entity_id=None,details=None):
    execute("INSERT INTO audit_logs VALUES(?,?,?,?,?,?,?)",(uid(),actor,action,entity,entity_id,json.dumps(details or {}),now()))
