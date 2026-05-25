"""
Prodapt Helpdesk 3.0 — Phase 2
FastAPI + Jinja2 (No Node.js required)
Run: python main.py
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import uvicorn, os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Prodapt Helpdesk 3.0", version="2.0.0")

# Static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Routers
from app.routes.auth       import router as auth_router
from app.routes.dashboard  import router as dash_router
from app.routes.complaints import router as comp_router
from app.routes.users_routes import router as users_router
from app.routes.ai_routes  import router as ai_router
from app.routes.etl_routes import router as etl_router
from app.routes.pages      import router as pages_router

app.include_router(auth_router)
app.include_router(dash_router)
app.include_router(comp_router)
app.include_router(users_router)
app.include_router(ai_router)
app.include_router(etl_router)
app.include_router(pages_router)

@app.get("/health")
def health():
    return {"status": "OK", "version": "2.0.0",
            "message": "Prodapt Helpdesk Phase 2 — FastAPI + OpenAI"}

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════╗
║        Prodapt Helpdesk 3.0 — Phase 2               ║
║        FastAPI + OpenAI GPT-4o + ETL Pipeline       ║
╚══════════════════════════════════════════════════════╝

  URL    : http://localhost:8000
  Docs   : http://localhost:8000/docs

  Demo Accounts:
    admin@helpdesk.com      / admin123
    agent@helpdesk.com      / agent123
    supervisor@helpdesk.com / super123
    customer@helpdesk.com   / cust123
""")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
