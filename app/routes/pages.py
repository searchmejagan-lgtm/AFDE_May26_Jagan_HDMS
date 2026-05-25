from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.auth import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/etl", response_class=HTMLResponse)
async def etl_page(request: Request, user=Depends(get_current_user)):
    return templates.TemplateResponse("pages/etl_dashboard.html",
                                      {"request": request, "user": user})

@router.get("/", response_class=HTMLResponse)
async def root(request: Request):
    from fastapi.responses import RedirectResponse
    return RedirectResponse("/dashboard")
