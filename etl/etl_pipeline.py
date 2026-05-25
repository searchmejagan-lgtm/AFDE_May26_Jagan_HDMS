"""
Prodapt Helpdesk Phase 2 — Python ETL Pipeline
Extract -> Transform -> Load using Pandas
"""
import pandas as pd, json, os, pathlib
from datetime import datetime

BASE   = pathlib.Path(__file__).parent
INPUT  = BASE / "datasets" / "tickets_raw.csv"
OUTPUT = BASE / "output"

def extract():
    print("\n" + "="*55)
    print("  STAGE 1: EXTRACT")
    print("="*55)
    df = pd.read_csv(INPUT)
    print(f"  ✔ Loaded {len(df)} rows from {INPUT.name}")
    return df

def transform(df):
    print("\n" + "="*55)
    print("  STAGE 2: TRANSFORM")
    print("="*55)
    raw = len(df)

    # Remove duplicate ticket IDs
    before = len(df)
    df = df.drop_duplicates(subset=["ticket_id"], keep="first")
    dupes = before - len(df)
    print(f"  ✔ Duplicates removed : {dupes}  ({before} -> {len(df)})")

    # Drop rows missing critical fields
    before = len(df)
    df = df.dropna(subset=["ticket_id","category","priority","status"])
    nulls = before - len(df)
    print(f"  ✔ Null rows dropped  : {nulls}")

    # Normalize text
    df["priority"]   = df["priority"].str.strip().str.title()
    df["status"]     = df["status"].str.strip().str.title()
    df["category"]   = df["category"].str.strip()
    df["department"] = df["department"].str.strip().str.upper()

    # Fix invalid values
    valid_pri = {"Low","Medium","High","Critical"}
    valid_sta = {"Open","Assigned","In Progress","Pending Customer Response",
                 "Escalated","Resolved","Closed"}
    df["priority"] = df["priority"].apply(lambda x: x if x in valid_pri else "Medium")
    df["status"]   = df["status"].apply(lambda x: x if x in valid_sta else "Open")

    # Parse datetimes
    for col in ["created_at","resolved_at","sla_deadline"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    # Recalculate resolution_hours where missing
    mask = df["resolved_at"].notna() & df["resolution_hours"].isna()
    df.loc[mask,"resolution_hours"] = (
        (df.loc[mask,"resolved_at"] - df.loc[mask,"created_at"])
        .dt.total_seconds() / 3600).round(2)

    # Recompute sla_breached
    now = pd.Timestamp.utcnow().tz_localize(None)
    df["sla_breached"] = df.apply(
        lambda r: (r["resolved_at"] if pd.notna(r["resolved_at"]) else now) > r["sla_deadline"]
        if pd.notna(r["sla_deadline"]) else False, axis=1)

    # Derived columns
    df["created_month"] = df["created_at"].dt.to_period("M").astype(str)
    df["created_year"]  = df["created_at"].dt.year.astype(str)

    print(f"  ✔ Datetime parsing & SLA recomputation complete")
    print(f"  ✔ Derived columns added")
    print(f"  ✔ Final clean rows: {len(df)}")
    return df, {"raw_count":raw,"cleaned_count":len(df),
                "duplicates_removed":dupes,"nulls_dropped":nulls}

def load(df, rpt):
    print("\n" + "="*55)
    print("  STAGE 3: LOAD")
    print("="*55)
    OUTPUT.mkdir(exist_ok=True)

    # Save cleaned CSV
    save = df.copy()
    for c in ["created_at","resolved_at","sla_deadline"]:
        save[c] = save[c].astype(str)
    save.to_csv(OUTPUT/"tickets_cleaned.csv", index=False)
    print(f"  ✔ tickets_cleaned.csv")

    # Aggregates
    status_dist   = df["status"].value_counts().reset_index()
    status_dist.columns = ["status","count"]
    status_dist["percentage"] = (status_dist["count"]/len(df)*100).round(1)

    priority_dist = df["priority"].value_counts().reset_index()
    priority_dist.columns = ["priority","count"]
    priority_dist["percentage"] = (priority_dist["count"]/len(df)*100).round(1)

    cat_dist      = df["category"].value_counts().reset_index()
    cat_dist.columns = ["category","count"]
    cat_dist["percentage"] = (cat_dist["count"]/len(df)*100).round(1)

    dept_dist     = df["department"].value_counts().reset_index()
    dept_dist.columns = ["department","count"]

    # Avg resolution by category
    rdf = df[pd.to_numeric(df["resolution_hours"],errors="coerce").notna()].copy()
    rdf["resolution_hours"] = pd.to_numeric(rdf["resolution_hours"],errors="coerce")
    avg_res = (rdf.groupby("category")["resolution_hours"]
               .agg(avg_hours="mean",min_hours="min",max_hours="max",resolved_count="count")
               .round(2).reset_index())

    # Monthly trend
    monthly = df.groupby("created_month").size().reset_index(name="count")
    monthly = monthly.sort_values("created_month")

    # SLA summary
    sla_sum = {
        "total":    int(len(df)),
        "breached": int(df["sla_breached"].sum()),
        "compliant":int((~df["sla_breached"]).sum()),
        "breach_rate_pct": round(df["sla_breached"].mean()*100,1)
    }
    sla_pri = (df.groupby("priority")["sla_breached"]
               .agg(total="count",breached="sum").reset_index())
    sla_pri["breach_rate_pct"] = (sla_pri["breached"]/sla_pri["total"]*100).round(1)

    # Agent performance
    adf = df[df["assigned_agent"].notna() & (df["assigned_agent"]!="")]
    agent_perf = adf.groupby("assigned_agent").agg(
        total_assigned=("ticket_id","count"),
        resolved=("status",lambda x:(x.isin(["Resolved","Closed"])).sum())
    ).reset_index()
    agent_perf["resolution_rate_pct"] = (
        agent_perf["resolved"]/agent_perf["total_assigned"]*100).round(1)

    # CSAT
    cdf = df[pd.to_numeric(df["satisfaction_score"],errors="coerce").notna()].copy()
    cdf["satisfaction_score"] = pd.to_numeric(cdf["satisfaction_score"],errors="coerce")
    csat = {
        "avg_score": round(float(cdf["satisfaction_score"].mean()),2) if len(cdf) else None,
        "total_responses": int(len(cdf)),
        "distribution": {str(k):int(v) for k,v in
                         cdf["satisfaction_score"].value_counts().sort_index().items()}
    }

    analytics = {
        "generated_at": datetime.utcnow().isoformat(),
        "etl_summary":  rpt,
        "overview": {
            "total_tickets": int(len(df)),
            "open":          int((df["status"]=="Open").sum()),
            "in_progress":   int((df["status"]=="In Progress").sum()),
            "resolved":      int((df["status"]=="Resolved").sum()),
            "closed":        int((df["status"]=="Closed").sum()),
            "escalated":     int((df["status"]=="Escalated").sum()),
        },
        "status_distribution":        status_dist.to_dict(orient="records"),
        "priority_distribution":      priority_dist.to_dict(orient="records"),
        "category_distribution":      cat_dist.to_dict(orient="records"),
        "department_distribution":    dept_dist.to_dict(orient="records"),
        "avg_resolution_by_category": avg_res.to_dict(orient="records"),
        "monthly_trend":              monthly.to_dict(orient="records"),
        "sla_summary":                sla_sum,
        "sla_by_priority":            sla_pri.to_dict(orient="records"),
        "agent_performance":          agent_perf.to_dict(orient="records"),
        "csat_summary":               csat,
    }

    (OUTPUT/"analytics.json").write_text(json.dumps(analytics,indent=2,default=str))
    print(f"  ✔ analytics.json")

    log = {"run_at":datetime.utcnow().isoformat(),**rpt,"status":"SUCCESS"}
    (OUTPUT/"etl_run_log.json").write_text(json.dumps(log,indent=2))
    print(f"  ✔ etl_run_log.json")
    return analytics

def run():
    print("\n╔═══════════════════════════════════════════════════╗")
    print("║   Prodapt Helpdesk — ETL Pipeline   Phase 2      ║")
    print("╚═══════════════════════════════════════════════════╝")
    df       = extract()
    df, rpt  = transform(df)
    analytics= load(df, rpt)
    print("\n" + "="*55)
    print("  ETL COMPLETE ✅")
    print("="*55)
    print(f"  Raw rows     : {rpt['raw_count']}")
    print(f"  Cleaned rows : {rpt['cleaned_count']}")
    print(f"  Duplicates   : {rpt['duplicates_removed']}")
    print(f"  SLA breach % : {analytics['sla_summary']['breach_rate_pct']}%")
    print(f"  Avg CSAT     : {analytics['csat_summary']['avg_score']}")
    print("="*55 + "\n")

if __name__ == "__main__":
    run()
