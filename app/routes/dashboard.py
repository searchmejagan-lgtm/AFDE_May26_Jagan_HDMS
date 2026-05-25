from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.auth import get_current_user
from app.database import COMPLAINTS, FEEDBACK, HISTORY
from datetime import datetime

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, user=Depends(get_current_user)):
    complaints = COMPLAINTS
    now = datetime.utcnow()

    by_status   = {}
    by_priority = {}
    by_category = {}
    sla_breached = 0

    for c in complaints:
        by_status[c["status"]]         = by_status.get(c["status"], 0) + 1
        by_priority[c["priority"]]     = by_priority.get(c["priority"], 0) + 1
        by_category[c["category_name"]]= by_category.get(c["category_name"], 0) + 1
        if c["sla_breached"] or datetime.fromisoformat(c["sla_deadline"]) < now:
            sla_breached += 1

    resolved = by_status.get("Resolved", 0) + by_status.get("Closed", 0)
    avg_rating = None
    if FEEDBACK:
        avg_rating = round(sum(f["rating"] for f in FEEDBACK) / len(FEEDBACK), 1)

    recent = sorted(HISTORY, key=lambda x: x["updated_at"], reverse=True)[:8]

    return templates.TemplateResponse("pages/dashboard.html", {
        "request": request, "user": user,
        "total": len(complaints),
        "open": by_status.get("Open", 0),
        "in_progress": by_status.get("In Progress", 0),
        "resolved": resolved,
        "escalated": by_status.get("Escalated", 0),
        "sla_breached": sla_breached,
        "avg_rating": avg_rating,
        "by_status": by_status,
        "by_priority": by_priority,
        "by_category": by_category,
        "recent_activity": recent,
    })
