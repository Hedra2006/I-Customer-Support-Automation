"""AI classification, sentiment, priority, KB retrieval and draft replies.

Demo mode: deterministic rule-based engine (no credentials needed).
Live mode: if OPENAI_API_KEY / LLM_API_KEY is set, call an OpenAI-compatible
chat API requesting structured JSON, then validate it with validate_analysis().
Never invent policy: drafts may only cite retrieved KB articles; when no
article matches, the draft explicitly says a human must confirm.
"""
from __future__ import annotations
import json, os, re, urllib.request
from dataclasses import dataclass, asdict

CATEGORIES = ["Billing","Technical Support","Account Issues","Refund Requests","General Inquiries","Complaints"]
SENTIMENTS = ["Positive","Neutral","Negative","Frustrated"]
PRIORITIES = ["Low","Medium","High","Critical"]

KEYWORDS = {
 "Refund Requests": ["refund","money back","return my money","chargeback","استرداد","استرجاع فلوس","رجعولي"],
 "Billing": ["invoice","billing","charged","payment","paid","price","subscription","فاتورة","دفع","خصم","اشتراك"],
 "Technical Support": ["error","bug","crash","not working","broken","login page","app freezes","مش شغال","عطل","خطأ"],
 "Account Issues": ["password","locked","account access","cannot log in","can't log in","verify my account","كلمة السر","حسابي مقفول","مش قادر ادخل"],
 "Complaints": ["complaint","terrible","awful","unacceptable","worst","angry","شكوى","سيئ جدا","غير مقبول"],
}
FRUSTRATED = ["furious","frustrated","angry","unacceptable","third time","still waiting","escalate","lawyer","غاضب","زهقت","للمرة الثالثة"]
NEGATIVE = ["bad","poor","disappointed","problem","issue","failed","wrong","مشكلة","فشل","غلط"]
POSITIVE = ["thank","great","excellent","happy","love","شكرا","ممتاز","رائع"]
URGENT = ["urgent","immediately","asap","critical","emergency","down for everyone","عاجل","فورا","طارئ"]
ROUTING = {"Billing":"Billing Team","Refund Requests":"Billing Team","Technical Support":"Technical Support",
 "Account Issues":"Account Team","General Inquiries":"General Support","Complaints":"Human Supervisor"}

def detect_language(text:str)->str:
    return "ar" if re.search(r"[\u0600-\u06FF]", text or "") else "en"

def extract_entities(text:str)->dict:
    return {
      "emails": re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", text or ""),
      "order_ids": re.findall(r"\b(?:ORD|ORDER|#)[- ]?([A-Z0-9]{4,})\b", text or "", re.I),
      "amounts": re.findall(r"(?:\$|EGP|USD|جنيه)\s?\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s?(?:EGP|USD|جنيه|\$)", text or "", re.I),
      "phone_numbers": re.findall(r"\+?\d[\d -]{7,}\d", text or ""),
    }

def classify(text:str)->dict:
    t=(text or "").lower()
    scores={c:sum(2 if k in t else 0 for k in words) for c,words in KEYWORDS.items()}
    # refund outranks billing when both match (more specific)
    if scores.get("Refund Requests",0)>0: scores["Refund Requests"]+=2
    if scores.get("Complaints",0)>0 and any(w in t for w in FRUSTRATED): scores["Complaints"]+=1
    category=max(scores,key=scores.get) if max(scores.values(),default=0)>0 else "General Inquiries"
    if any(w in t for w in FRUSTRATED): sentiment="Frustrated"
    elif any(w in t for w in NEGATIVE): sentiment="Negative"
    elif any(w in t for w in POSITIVE): sentiment="Positive"
    else: sentiment="Neutral"
    urgent=any(w in t for w in URGENT)
    if urgent and (sentiment in ("Frustrated","Negative") or category in ("Technical Support","Complaints")):
        priority="Critical"
    elif urgent or sentiment=="Frustrated" or category=="Complaints":
        priority="High"
    elif category in ("Billing","Refund Requests","Account Issues") or sentiment=="Negative":
        priority="Medium"
    else:
        priority="Low"
    intent={"Billing":"billing_question","Refund Requests":"request_refund","Technical Support":"report_technical_issue",
      "Account Issues":"account_access_help","Complaints":"file_complaint","General Inquiries":"general_question"}[category]
    clean=" ".join((text or "").split())
    summary=(clean[:157]+"...") if len(clean)>160 else clean
    result={"intent":intent,"category":category,"sentiment":sentiment,"priority":priority,
      "language":detect_language(text),"entities":extract_entities(text),"summary":summary,
      "department":ROUTING[category],"escalation_risk": sentiment=="Frustrated" or priority=="Critical",
      "requires_human_approval": category in ("Refund Requests","Billing","Complaints") or priority in ("High","Critical"),
      "confidence": 0.92 if max(scores.values(),default=0)>=2 else 0.62,"mode":"demo"}
    validate_analysis(result)
    return result

def validate_analysis(data:dict)->dict:
    assert data["category"] in CATEGORIES, "invalid category"
    assert data["sentiment"] in SENTIMENTS, "invalid sentiment"
    assert data["priority"] in PRIORITIES, "invalid priority"
    assert isinstance(data.get("entities",{}),dict)
    assert data.get("department") in set(ROUTING.values())
    return data

def retrieve_kb(text:str, articles:list[dict], limit:int=3)->list[dict]:
    words=set(re.findall(r"[a-zA-Z\u0600-\u06FF]{3,}", (text or "").lower()))
    scored=[]
    for a in articles:
        hay=(a.get("title","")+" "+a.get("content","")+" "+a.get("category","")).lower()
        score=sum(1 for w in words if w in hay)
        if score: scored.append({**a,"score":score})
    return sorted(scored,key=lambda x:-x["score"])[:limit]

def draft_reply(message:str, analysis:dict, kb:list[dict], customer_name:str="there")->dict:
    lang=analysis.get("language","en")
    if kb:
        facts=" ".join(a["content"].strip() for a in kb[:2])
        body=(f"Hi {customer_name}, thanks for reaching out. Based on our help articles: {facts} "
              f"If this does not resolve it, a member of our {analysis['department']} will follow up.")
        grounded=True
    else:
        body=(f"Hi {customer_name}, thanks for reaching out. I have passed your message to our "
              f"{analysis['department']} so a human can confirm the correct answer for your case. "
              "We will reply here as soon as we have checked it.")
        grounded=False
    if lang=="ar":
        body="أهلًا بيك، شكرًا لتواصلك معانا. " + ("حسب مقالات المساعدة عندنا: "+" ".join(a["content"] for a in kb[:2]) if kb else
          f"حوّلت رسالتك لفريق {analysis['department']} عشان حد من الفريق يراجعها ويأكد الرد الصح لحالتك، وهنرد عليك هنا قريب.")
    return {"draft":body,"grounded_in_kb":grounded,"kb_article_ids":[a.get("id") for a in kb],
      "requires_human_approval":True,  # policy: every AI draft is approved by a human before sending
      "sensitive":bool(analysis.get("requires_human_approval"))}

def analyze_with_llm(text:str)->dict:
    """Live LLM path (OpenAI-compatible). Falls back to demo on any failure."""
    key=os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
    if not key or os.getenv("DEMO_MODE","true").lower()=="true":
        return classify(text)
    payload={"model":os.getenv("LLM_MODEL","gpt-4o-mini"),"response_format":{"type":"json_object"},
      "messages":[{"role":"system","content":f"Return JSON with intent,category one of {CATEGORIES},sentiment one of {SENTIMENTS},priority one of {PRIORITIES},language,entities,summary,department,escalation_risk,requires_human_approval,confidence."},
      {"role":"user","content":text}]}
    req=urllib.request.Request(os.getenv("LLM_BASE_URL","https://api.openai.com/v1")+"/chat/completions",
      data=json.dumps(payload).encode(),headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=30) as r:
            data=json.loads(json.load(r)["choices"][0]["message"]["content"])
        data["department"]=ROUTING.get(data.get("category"),"General Support"); data["mode"]="live-llm"
        return validate_analysis(data)
    except Exception:
        result=classify(text); result["mode"]="demo-fallback-after-llm-error"; return result
