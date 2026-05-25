from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.auth import get_current_user, require_roles
from app.database import (COMPLAINTS, HISTORY, FEEDBACK, CATEGORIES,
                           USERS, gen_id, now_iso, next_complaint_id, SLA_HOURS)
from datetime import datetime, timedelta
from typing import Optional

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

def get_agents():
    return [u for u in USERS if u["role"] == "agent" and u["active"]]

@router.get("/tickets", response_class=HTMLResponse)
async def ticket_list(request: Request, user=Depends(get_current_user),
                      status: str="", priority: str="", search: str=""):
    complaints = list(COMPLAINTS)
    if user["role"] == "customer":
        complaints = [c for c in complaints if c["customer_id"] == user["id"]]
    elif user["role"] == "agent":
        complaints = [c for c in complaints if c["assigned_to"] == user["id"] or not c["assigned_to"]]
    if status:  complaints = [c for c in complaints if c["status"] == status]
    if priority: complaints = [c for c in complaints if c["priority"] == priority]
    if search:
        s = search.lower()
        complaints = [c for c in complaints if s in c["id"].lower()
                      or s in c["description"].lower() or s in c["customer_name"].lower()]
    complaints.sort(key=lambda x: x["created_at"], reverse=True)
    return templates.TemplateResponse("pages/tickets.html", {
        "request": request, "user": user, "complaints": complaints,
        "filter_status": status, "filter_priority": priority, "search": search,
        "total": len(complaints)
    })

@router.get("/tickets/new", response_class=HTMLResponse)
async def new_ticket_page(request: Request, user=Depends(get_current_user)):
    return templates.TemplateResponse("pages/new_ticket.html", {
        "request": request, "user": user, "categories": CATEGORIES
    })

@router.post("/tickets/new")
async def create_ticket(request: Request, user=Depends(get_current_user),
                        category_id: str=Form(...), priority: str=Form(...),
                        description: str=Form(...),
                        contact_email: str=Form(""), contact_phone: str=Form("")):
    cat = next((c for c in CATEGORIES if c["id"] == category_id), None)
    if not cat:
        raise HTTPException(400, "Invalid category")
    hrs = SLA_HOURS.get(priority, 72)
    sla = (datetime.utcnow() + timedelta(hours=hrs)).isoformat()
    cid = next_complaint_id()
    complaint = {
        "id": cid, "customer_id": user["id"], "customer_name": user["name"],
        "category_id": category_id, "category_name": cat["name"],
        "priority": priority, "status": "Open", "description": description,
        "assigned_to": None, "assigned_name": None,
        "created_at": now_iso(), "updated_at": now_iso(),
        "sla_deadline": sla, "sla_breached": False,
        "resolution": None, "contact_email": contact_email, "contact_phone": contact_phone
    }
    COMPLAINTS.append(complaint)
    HISTORY.append({"id": gen_id(), "complaint_id": cid, "updated_by": user["name"],
                    "old_status": None, "new_status": "Open",
                    "note": "Ticket created.", "updated_at": now_iso()})
    return RedirectResponse(f"/tickets/{cid}?success=Ticket+created", status_code=302)

@router.get("/tickets/{complaint_id}", response_class=HTMLResponse)
async def ticket_detail(request: Request, complaint_id: str, user=Depends(get_current_user)):
    complaint = next((c for c in COMPLAINTS if c["id"] == complaint_id), None)
    if not complaint:
        raise HTTPException(404, "Ticket not found")
    if user["role"] == "customer" and complaint["customer_id"] != user["id"]:
        raise HTTPException(403, "Access denied")
    history = sorted([h for h in HISTORY if h["complaint_id"] == complaint_id],
                     key=lambda x: x["updated_at"])
    feedback = next((f for f in FEEDBACK if f["complaint_id"] == complaint_id), None)
    agents = get_agents()
    statuses = ["Open","Assigned","In Progress","Pending Customer Response",
                "Escalated","Resolved","Closed"]
    return templates.TemplateResponse("pages/ticket_detail.html", {
        "request": request, "user": user, "complaint": complaint,
        "history": history, "feedback": feedback,
        "agents": agents, "statuses": statuses
    })

@router.post("/tickets/{complaint_id}/update")
async def update_ticket(complaint_id: str, user=Depends(require_roles("agent","supervisor","admin")),
                        status: str=Form(""), assigned_to: str=Form(""),
                        note: str=Form(...), resolution: str=Form("")):
    complaint = next((c for c in COMPLAINTS if c["id"] == complaint_id), None)
    if not complaint:
        raise HTTPException(404, "Ticket not found")
    old_status = complaint["status"]
    if status: complaint["status"] = status
    if resolution: complaint["resolution"] = resolution
    if assigned_to:
        agent = next((u for u in USERS if u["id"] == assigned_to), None)
        if agent:
            complaint["assigned_to"] = agent["id"]
            complaint["assigned_name"] = agent["name"]
            if complaint["status"] == "Open":
                complaint["status"] = "Assigned"
    elif assigned_to == "":
        pass
    complaint["sla_breached"] = datetime.utcnow() > datetime.fromisoformat(complaint["sla_deadline"])
    complaint["updated_at"] = now_iso()
    HISTORY.append({"id": gen_id(), "complaint_id": complaint_id,
                    "updated_by": user["name"], "old_status": old_status,
                    "new_status": complaint["status"],
                    "note": note or f"Status updated to {complaint['status']}",
                    "updated_at": now_iso()})
    return RedirectResponse(f"/tickets/{complaint_id}?success=Updated", status_code=302)

@router.post("/tickets/{complaint_id}/feedback")
async def submit_feedback(complaint_id: str, user=Depends(require_roles("customer")),
                          rating: int=Form(...), comments: str=Form("")):
    complaint = next((c for c in COMPLAINTS if c["id"] == complaint_id), None)
    if not complaint or complaint["customer_id"] != user["id"]:
        raise HTTPException(403, "Access denied")
    if complaint["status"] not in ("Resolved", "Closed"):
        raise HTTPException(400, "Can only rate resolved tickets")
    FEEDBACK.append({"id": gen_id(), "complaint_id": complaint_id,
                     "customer_id": user["id"], "rating": rating,
                     "comments": comments, "submitted_at": now_iso()})
    complaint["status"] = "Closed"
    complaint["updated_at"] = now_iso()
    HISTORY.append({"id": gen_id(), "complaint_id": complaint_id,
                    "updated_by": user["name"], "old_status": "Resolved",
                    "new_status": "Closed", "note": "Customer submitted feedback.",
                    "updated_at": now_iso()})
    return RedirectResponse(f"/tickets/{complaint_id}?success=Thank+you+for+your+feedback", status_code=302)
