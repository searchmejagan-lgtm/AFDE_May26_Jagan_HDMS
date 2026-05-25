from fastapi import APIRouter, Request, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.auth import authenticate, create_token, get_user_by_email
from app.database import USERS, gen_id, now_iso, hash_pwd
from app.database import USERS, gen_id, now_iso

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("pages/login.html", {"request": request})

@router.post("/login")
async def login_post(response: Response, email: str = Form(...), password: str = Form(...)):
    user = authenticate(email, password)
    if not user:
        return RedirectResponse("/login?error=Invalid+credentials", status_code=302)
    token = create_token(user["id"], user["role"])
    resp = RedirectResponse("/dashboard", status_code=302)
    resp.set_cookie("hd_token", token, httponly=True, max_age=28800)
    return resp

@router.get("/logout")
async def logout():
    resp = RedirectResponse("/login", status_code=302)
    resp.delete_cookie("hd_token")
    return resp

@router.post("/register")
async def register(response: Response,
                   name: str = Form(...), email: str = Form(...), password: str = Form(...)):
    if get_user_by_email(email):
        return RedirectResponse("/login?error=Email+already+registered", status_code=302)
    user = {"id": gen_id(), "name": name, "email": email,
            "password": hash_pwd(password), "role": "customer", "active": True}
    USERS.append(user)
    token = create_token(user["id"], user["role"])
    resp = RedirectResponse("/dashboard", status_code=302)
    resp.set_cookie("hd_token", token, httponly=True, max_age=28800)
    return resp
