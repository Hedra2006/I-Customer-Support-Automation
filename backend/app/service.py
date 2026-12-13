"""Core service layer shared by FastAPI app and stdlib demo server."""
from __future__ import annotations
import hashlib, json, os, re, urllib.request
from . import db
from .ai_engine import analyze_with_llm, retrieve_kb, draft_reply

class ValidationError(ValueError): pass

def _clean(v,field,maxlen=5000):
    v=(v or "").strip()
    if not v: raise ValidationError(f"{field} is required")
    if len(v)>maxlen: raise ValidationError(f"{field} is too long")
    return v

def notify(ticket_id,channel,recipient,body):
    status="queued-demo"
    if channel=="telegram" and os.getenv("TELEGRAM_BOT_TOKEN") and recipient:
        try:
            data=json.dumps({"chat_id":recipient,"text":body}).encode()
            req=urllib.request.Request(f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage",
                data=data,headers={"Content-Type":"application/json"})
            urllib.request.urlopen(req,timeout=10); status="sent"
        except Exception as e: status=f"failed:{type(e).__name__}"
    if channel=="email" and os.getenv("SMTP_HOST"):
        status="queued-smtp-configured"  # real SMTP send is in docs; never fake 'sent'
    db.execute("INSERT INTO notifications VALUES(?,?,?,?,?,?,?)",
        (db.uid(),ticket_id,channel,str(recipient),body,status,db.now()))
    return status

def create_ticket_from_message(*,name,email,message,source="web",external_id=None,telegram_id=None,seed=False):
    name=_clean(name,"name",200); message=_clean(message,"message")
    if email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$",email): raise ValidationError("invalid email")
    if source not in ("web","email","telegram","n8n"): raise ValidationError("invalid source")
    idem=hashlib.sha256(f"{source}|{external_id or email or telegram_id}|{message}".encode()).hexdigest()
    existing=db.one("SELECT * FROM tickets WHERE idempotency_key=? OR (external_id IS NOT NULL AND external_id=?)",(idem,external_id))
    if existing: return {**get_ticket(existing["id"]),"duplicate":True}
    analysis=analyze_with_llm(message)
    cust=db.one("SELECT * FROM customers WHERE email=? OR telegram_id=?",(email,telegram_id)) if (email or telegram_id) else None
    if not cust:
        cid=db.uid(); db.execute("INSERT INTO customers VALUES(?,?,?,?,?,?,?)",(cid,name,email,None,telegram_id,db.now(),db.now()))
    else: cid=cust["id"]
    tid=db.uid(); subject=analysis["summary"][:90] or "Support request"
    db.execute("INSERT INTO tickets(id,customer_id,subject,category,priority,sentiment,status,department,assigned_agent_id,source,external_id,idempotency_key,created_at,updated_at,resolved_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (tid,cid,subject,analysis["category"],analysis["priority"],analysis["sentiment"],"open",analysis["department"],None,source,external_id,idem,db.now(),db.now(),None))
    db.execute("INSERT INTO messages VALUES(?,?,?,?,?,?)",(db.uid(),tid,"customer",message,1,db.now()))
    db.execute("INSERT INTO ai_analysis_results VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (db.uid(),tid,analysis["intent"],analysis["category"],analysis["sentiment"],analysis["priority"],analysis["language"],
         json.dumps(analysis["entities"]),analysis["summary"],analysis["confidence"],analysis["mode"],json.dumps(analysis),db.now()))
    db.execute("INSERT INTO ticket_assignments VALUES(?,?,?,?,?,?)",(db.uid(),tid,None,analysis["department"],"AI routing",db.now()))
    kb=retrieve_kb(message, db.rows("SELECT * FROM knowledge_base_articles"))
    draft=draft_reply(message,analysis,kb,name.split()[0])
    db.execute("INSERT INTO messages VALUES(?,?,?,?,?,?)",(db.uid(),tid,"ai_draft",draft["draft"],0,db.now()))
    notify(tid,"telegram",os.getenv("TELEGRAM_ADMIN_CHAT_ID","demo-admin"),
           f"New {analysis['priority']} ticket ({analysis['category']}) -> {analysis['department']}: {analysis['summary']}")
    if email: notify(tid,"email",email,f"We received your request. Ticket {tid[:8]} is with {analysis['department']}.")
    db.audit("system","ticket.created","ticket",tid,{"source":source,"category":analysis["category"]})
    return {**get_ticket(tid),"duplicate":False,"analysis":analysis,"draft":draft}

def get_ticket(tid):
    t=db.one("SELECT t.*,c.name customer_name,c.email customer_email FROM tickets t JOIN customers c ON c.id=t.customer_id WHERE t.id=?",(tid,))
    if not t: return None
    t["messages"]=db.rows("SELECT * FROM messages WHERE ticket_id=? ORDER BY created_at",(tid,))
    a=db.one("SELECT * FROM ai_analysis_results WHERE ticket_id=? ORDER BY created_at DESC",(tid,))
    t["analysis"]=json.loads(a["raw_json"]) if a else None
    return t

def list_tickets(q="",status="",category="",priority="",department=""):
    sql="SELECT t.*,c.name customer_name,c.email customer_email FROM tickets t JOIN customers c ON c.id=t.customer_id WHERE 1=1"; p=[]
    for col,val in [("t.status",status),("t.category",category),("t.priority",priority),("t.department",department)]:
        if val: sql+=f" AND {col}=?"; p.append(val)
    if q: sql+=" AND (t.subject LIKE ? OR c.name LIKE ? OR c.email LIKE ?)"; p+= [f"%{q}%"]*3
    return db.rows(sql+" ORDER BY t.created_at DESC",p)

def update_ticket(tid,*,status=None,department=None,assigned_agent_id=None,actor="agent"):
    t=db.one("SELECT * FROM tickets WHERE id=?",(tid,))
    if not t: raise ValidationError("ticket not found")
    if status:
        if status not in ("open","in_progress","waiting_customer","resolved","closed"): raise ValidationError("invalid status")
        resolved=db.now() if status in ("resolved","closed") else None
        db.execute("UPDATE tickets SET status=?,resolved_at=?,updated_at=? WHERE id=?",(status,resolved,db.now(),tid))
    if department:
        db.execute("UPDATE tickets SET department=?,updated_at=? WHERE id=?",(department,db.now(),tid))
        db.execute("INSERT INTO ticket_assignments VALUES(?,?,?,?,?,?)",(db.uid(),tid,assigned_agent_id,department,"manual assignment",db.now()))
    db.audit(actor,"ticket.updated","ticket",tid,{"status":status,"department":department})
    return get_ticket(tid)

def approve_draft(tid,*,edited_text=None,actor="agent"):
    t=get_ticket(tid)
    if not t: raise ValidationError("ticket not found")
    drafts=[m for m in t["messages"] if m["sender_type"]=="ai_draft" and not m["approved"]]
    if not drafts and not edited_text: raise ValidationError("no pending AI draft")
    body=edited_text or drafts[-1]["body"]
    db.execute("INSERT INTO messages VALUES(?,?,?,?,?,?)",(db.uid(),tid,"agent",body,1,db.now()))
    if drafts: db.execute("UPDATE messages SET approved=1 WHERE id=?",(drafts[-1]["id"],))
    db.execute("UPDATE tickets SET status='waiting_customer',updated_at=? WHERE id=?",(db.now(),tid))
    if t.get("customer_email"): notify(tid,"email",t["customer_email"],body)
    db.audit(actor,"reply.approved_and_sent","ticket",tid,{})
    return get_ticket(tid)

def analytics():
    def grouped(col): return {r[col]:r["n"] for r in db.rows(f"SELECT {col},COUNT(*) n FROM tickets GROUP BY {col}")}
    total=db.one("SELECT COUNT(*) n FROM tickets")["n"]
    resolved=db.one("SELECT COUNT(*) n FROM tickets WHERE status IN ('resolved','closed')")["n"]
    avg=db.one("SELECT AVG((julianday(resolved_at)-julianday(created_at))*24) h FROM tickets WHERE resolved_at IS NOT NULL")
    return {"total_tickets":total,"open_tickets":db.one("SELECT COUNT(*) n FROM tickets WHERE status='open'")["n"],
      "resolved_tickets":resolved,"critical_tickets":db.one("SELECT COUNT(*) n FROM tickets WHERE priority='Critical'")["n"],
      "by_category":grouped("category"),"by_priority":grouped("priority"),"by_sentiment":grouped("sentiment"),
      "by_department":grouped("department"),"by_status":grouped("status"),
      "average_resolution_hours":round(avg["h"],2) if avg and avg["h"] is not None else None,
      "automation":{"ai_analyses":db.one("SELECT COUNT(*) n FROM ai_analysis_results")["n"],
        "drafts_pending_approval":db.one("SELECT COUNT(*) n FROM messages WHERE sender_type='ai_draft' AND approved=0")["n"],
        "notifications":db.rows("SELECT status,COUNT(*) n FROM notifications GROUP BY status")}}
