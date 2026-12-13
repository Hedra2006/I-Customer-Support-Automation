"""FastAPI application. Run: uvicorn app.main:app --reload (from backend/)
Demo mode works without credentials; see .env.example for live integrations."""
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from . import db, service
from .auth import require

app=FastAPI(title="AI Customer Support Automation",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173"],allow_methods=["*"],allow_headers=["*"])
@app.on_event("startup")
def startup(): db.init_db()

class Incoming(BaseModel):
    name:str=Field(min_length=1,max_length=200); email:EmailStr|None=None
    message:str=Field(min_length=1,max_length=5000); source:str="web"
    external_id:str|None=None; telegram_id:str|None=None
class TicketPatch(BaseModel):
    status:str|None=None; department:str|None=None; assigned_agent_id:str|None=None
class Approve(BaseModel):
    edited_text:str|None=None
class KBIn(BaseModel):
    title:str; category:str; content:str

def guard(headers,role="agent"):
    try: return require({k.lower():v for k,v in headers.items()},role)
    except PermissionError as e: raise HTTPException(401,str(e))

@app.get("/health")
def health(): return {"status":"ok","demo_mode":True}
@app.post("/api/messages",status_code=201)
def create_message(body:Incoming):
    try: return service.create_ticket_from_message(**body.model_dump())
    except service.ValidationError as e: raise HTTPException(422,str(e))
@app.post("/api/webhooks/email",status_code=201)
def email_webhook(body:Incoming): body.source="email"; return create_message(body)
@app.post("/api/webhooks/telegram",status_code=201)
async def telegram_webhook(req:Request):
    p=await req.json(); m=p.get("message",{}); frm=m.get("from",{})
    return service.create_ticket_from_message(name=frm.get("first_name","Telegram User"),email=None,
        message=m.get("text",""),source="telegram",external_id=str(m.get("message_id","")),
        telegram_id=str(frm.get("id","")) or None)
@app.post("/api/webhooks/n8n/{workflow}",status_code=201)
def n8n_webhook(workflow:str,body:Incoming): body.source="n8n"; return create_message(body)
@app.get("/api/tickets")
def tickets(request:Request,q:str="",status:str="",category:str="",priority:str="",department:str=""):
    guard(request.headers); return service.list_tickets(q,status,category,priority,department)
@app.get("/api/tickets/{ticket_id}")
def ticket(ticket_id:str,request:Request):
    guard(request.headers); t=service.get_ticket(ticket_id)
    if not t: raise HTTPException(404,"ticket not found")
    return t
@app.patch("/api/tickets/{ticket_id}")
def patch_ticket(ticket_id:str,body:TicketPatch,request:Request):
    user=guard(request.headers)
    try: return service.update_ticket(ticket_id,actor=user["actor"],**body.model_dump())
    except service.ValidationError as e: raise HTTPException(422,str(e))
@app.post("/api/tickets/{ticket_id}/approve-reply")
def approve(ticket_id:str,body:Approve,request:Request):
    user=guard(request.headers)
    try: return service.approve_draft(ticket_id,edited_text=body.edited_text,actor=user["actor"])
    except service.ValidationError as e: raise HTTPException(422,str(e))
@app.get("/api/analytics")
def analytics(request:Request): guard(request.headers); return service.analytics()
@app.get("/api/kb")
def kb(): return db.rows("SELECT * FROM knowledge_base_articles ORDER BY category,title")
@app.post("/api/kb",status_code=201)
def add_kb(body:KBIn,request:Request):
    guard(request.headers,"supervisor"); kid=db.uid()
    db.execute("INSERT INTO knowledge_base_articles VALUES(?,?,?,?,?,?)",(kid,body.title,body.category,body.content,db.now(),db.now()))
    return db.one("SELECT * FROM knowledge_base_articles WHERE id=?",(kid,))
