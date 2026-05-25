from fastapi import APIRouter, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.auth import require_roles
from app.database import USERS, gen_id, now_iso, hash_pwd

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/users", response_class=HTMLResponse)
async def users_page(request: Request, user=Depends(require_roles("admin"))):
    safe = [{k:v for k,v in u.items() if k != "password"} for u in USERS]
    return templates.TemplateResponse("pages/users.html",
                                      {"request":request,"user":user,"users":safe})

@router.post("/users/create")
async def create_user(user=Depends(require_roles("admin")),
                      name:str=Form(...), email:str=Form(...),
                      password:str=Form(...), role:str=Form(...)):
    if any(u["email"].lower()==email.lower() for u in USERS):
        raise HTTPException(409, "Email exists")
    USERS.append({"id":gen_id(),"name":name,"email":email,
                  "password":hash_pwd(password),"role":role,"active":True})
    return RedirectResponse("/users?success=User+created", status_code=302)

@router.post("/users/{uid}/toggle")
async def toggle_user(uid:str, user=Depends(require_roles("admin"))):
    u = next((x for x in USERS if x["id"]==uid), None)
    if not u: raise HTTPException(404,"User not found")
    u["active"] = not u["active"]
    return RedirectResponse("/users", status_code=302)
