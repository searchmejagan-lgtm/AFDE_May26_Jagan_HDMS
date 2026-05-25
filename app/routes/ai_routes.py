from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from app.auth import get_current_user, require_roles
from app.database import COMPLAINTS, HISTORY, CATEGORIES
from openai import OpenAI
import os, json, pathlib

router = APIRouter(prefix="/api/ai")

def client():
    key = os.getenv("OPENAI_API_KEY","")
    if not key:
        raise HTTPException(500, "OPENAI_API_KEY not set in .env")
    return OpenAI(api_key=key)

def parse_json(text):
    try:
        m = __import__("re").search(r"\{[\s\S]*\}", text)
        return json.loads(m.group()) if m else {}
    except: return {}

@router.post("/classify")
async def classify(body: dict, user=Depends(get_current_user)):
    desc = body.get("description","")
    if len(desc) < 10:
        raise HTTPException(400, "Description too short")
    cats = ", ".join(c["name"] for c in CATEGORIES)
    resp = client().chat.completions.create(
        model="gpt-4o", max_tokens=250,
        messages=[
            {"role":"system","content":"You are a ticket classifier. Respond ONLY with valid JSON, no markdown."},
            {"role":"user","content":
             f"Classify this complaint. Categories: {cats}\n\n"
             f"Complaint: \"{desc}\"\n\n"
             f"JSON: {{\"category\":\"exact name\",\"priority\":\"Low|Medium|High|Critical\","
             f"\"sentiment\":\"positive|neutral|negative|very_negative\",\"summary\":\"one line\"}}"}
        ])
    result = parse_json(resp.choices[0].message.content)
    cat = next((c for c in CATEGORIES if c["name"] == result.get("category")), None)
    return {**result, "category_id": cat["id"] if cat else None}

@router.post("/suggest/{complaint_id}")
async def suggest(complaint_id: str, user=Depends(require_roles("agent","supervisor","admin"))):
    c = next((x for x in COMPLAINTS if x["id"] == complaint_id), None)
    if not c: raise HTTPException(404, "Ticket not found")
    hist = [h for h in HISTORY if h["complaint_id"] == complaint_id]
    hist_text = "\n".join(f"- {h['updated_by']}: {h['note']}" for h in hist) or "None"
    resp = client().chat.completions.create(
        model="gpt-4o", max_tokens=600,
        messages=[
            {"role":"system","content":"You are a support expert. Respond ONLY with valid JSON."},
            {"role":"user","content":
             f"Analyze this ticket and give a resolution plan.\n"
             f"ID:{c['id']} Category:{c['category_name']} Priority:{c['priority']}\n"
             f"Description:{c['description']}\nHistory:\n{hist_text}\n\n"
             f"JSON: {{\"rootCause\":\"...\",\"steps\":[\"step1\",\"step2\",\"step3\"],"
             f"\"customerMessage\":\"...\"}}"}
        ])
    result = parse_json(resp.choices[0].message.content)
    return {"suggestion": result}

@router.post("/chat")
async def chat(body: dict, user=Depends(get_current_user)):
    messages = body.get("messages", [])
    complaint_id = body.get("complaint_id","")
    ctx = ""
    if complaint_id:
        c = next((x for x in COMPLAINTS if x["id"] == complaint_id), None)
        if c: ctx = f"\nContext: Ticket {c['id']} — {c['category_name']} | {c['status']} | {c['description']}"
    resp = client().chat.completions.create(
        model="gpt-4o", max_tokens=400,
        messages=[
            {"role":"system","content":f"You are a helpful helpdesk AI. Be concise. Role:{user['role']}.{ctx}"},
            *messages[-10:]
        ])
    return {"reply": resp.choices[0].message.content}

@router.post("/etl-summary")
async def etl_summary(user=Depends(require_roles("admin","supervisor"))):
    path = pathlib.Path("etl/output/analytics.json")
    if not path.exists():
        raise HTTPException(404, "Run ETL pipeline first")
    data = json.loads(path.read_text())
    resp = client().chat.completions.create(
        model="gpt-4o", max_tokens=600,
        messages=[
            {"role":"system","content":"You are a BI analyst. Write clear executive summaries."},
            {"role":"user","content":
             f"Write a 3-paragraph executive summary of this helpdesk ETL report.\n"
             f"Cover: ticket health, SLA compliance, top issues, recommendations.\n\n"
             f"Overview:{json.dumps(data.get('overview'))}\n"
             f"SLA:{json.dumps(data.get('sla_summary'))}\n"
             f"Categories:{json.dumps(data.get('category_distribution','')[:5])}\n"
             f"Resolution:{json.dumps(data.get('avg_resolution_by_category','')[:5])}\n"
             f"CSAT:{json.dumps(data.get('csat_summary'))}"}
        ])
    return {"summary": resp.choices[0].message.content}

@router.get("/insights")
async def insights(user=Depends(require_roles("admin","supervisor"))):
    path = pathlib.Path("etl/output/analytics.json")
    ctx = ""
    if path.exists():
        data = json.loads(path.read_text())
        ctx = json.dumps({"overview":data.get("overview"),
                          "sla":data.get("sla_summary"),
                          "categories":data.get("category_distribution","")[:5]})
    else:
        from app.database import COMPLAINTS as CL
        ctx = json.dumps({"total": len(CL),
                          "statuses": {s: sum(1 for c in CL if c["status"]==s)
                                       for s in set(c["status"] for c in CL)}})
    resp = client().chat.completions.create(
        model="gpt-4o", max_tokens=400,
        messages=[
            {"role":"system","content":"Helpdesk analyst. Respond ONLY valid JSON."},
            {"role":"user","content":
             f"3 insights and 3 recommendations from: {ctx}\n\n"
             f"JSON: {{\"insights\":[\"i1\",\"i2\",\"i3\"],\"recommendations\":[\"r1\",\"r2\",\"r3\"]}}"}
        ])
    return parse_json(resp.choices[0].message.content)
