from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from app.auth import require_roles, get_current_user
import json, pathlib, subprocess, sys

router = APIRouter(prefix="/api/etl")

ANALYTICS = pathlib.Path("etl/output/analytics.json")
LOG        = pathlib.Path("etl/output/etl_run_log.json")
ETL_SCRIPT = pathlib.Path("etl/etl_pipeline.py")

def read_json(p):
    return json.loads(p.read_text()) if p.exists() else None

@router.get("/analytics")
async def analytics(user=Depends(get_current_user)):
    data = read_json(ANALYTICS)
    if not data:
        raise HTTPException(404, "ETL data not found. Run the ETL pipeline first.")
    return data

@router.post("/run")
async def run_etl(user=Depends(require_roles("admin"))):
    if not ETL_SCRIPT.exists():
        raise HTTPException(404, "ETL script not found")
    try:
        result = subprocess.run(
            [sys.executable, str(ETL_SCRIPT)],
            capture_output=True, text=True, timeout=120
        )
        if result.returncode != 0:
            raise HTTPException(500, f"ETL failed: {result.stderr}")
        return {"message": "ETL completed successfully",
                "output": result.stdout, "log": read_json(LOG)}
    except subprocess.TimeoutExpired:
        raise HTTPException(500, "ETL timed out after 120 seconds")

@router.get("/log")
async def etl_log(user=Depends(require_roles("admin","supervisor"))):
    data = read_json(LOG)
    if not data: raise HTTPException(404, "No ETL log found")
    return data

@router.get("/tickets")
async def etl_tickets(page: int=1, limit: int=20,
                      user=Depends(require_roles("admin","supervisor"))):
    csv_path = pathlib.Path("etl/output/tickets_cleaned.csv")
    if not csv_path.exists():
        raise HTTPException(404, "Cleaned tickets not found. Run ETL first.")
    import pandas as pd
    df = pd.read_csv(csv_path)
    total = len(df)
    start = (page-1)*limit
    chunk = df.iloc[start:start+limit].fillna("").to_dict(orient="records")
    return {"total": total, "page": page, "limit": limit,
            "pages": (total+limit-1)//limit, "tickets": chunk}
