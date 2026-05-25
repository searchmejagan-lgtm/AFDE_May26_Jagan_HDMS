import pandas as pd, random
from datetime import datetime, timedelta

random.seed(42)
DEPTS      = ["IT","HR","Finance","Operations","Sales","Marketing","Legal","Facilities"]
CATEGORIES = ["Billing Issues","Service Disruption","Product Defects",
              "Technical Problems","Delivery Delays","Account Issues","Customer Service"]
PRIORITIES = ["Low","Medium","High","Critical"]
STATUSES   = ["Open","Assigned","In Progress","Resolved","Closed","Escalated"]
AGENTS     = ["Alex Agent","Maria Chen","David Kim","Sarah Johnson",
               "Raj Patel","Emma Wilson","Carlos Mendez","Priya Nair"]
SLA        = {"Critical":4,"High":24,"Medium":72,"Low":168}
base       = datetime(2024,1,1)
rows       = []

for i in range(1,251):
    pri    = random.choices(PRIORITIES,[0.10,0.40,0.35,0.15])[0]
    stat   = random.choices(STATUSES, [0.15,0.10,0.20,0.35,0.12,0.08])[0]
    cat    = random.choice(CATEGORIES)
    dept   = random.choice(DEPTS)
    created= base + timedelta(days=random.randint(0,365), hours=random.randint(0,23))
    sla_dl = created + timedelta(hours=SLA[pri])
    res_at = None; res_hrs = None
    if stat in ("Resolved","Closed"):
        res_hrs = random.randint(1, SLA[pri]*2)
        res_at  = created + timedelta(hours=res_hrs)
    agent   = random.choice(AGENTS) if stat != "Open" else None
    breached= (res_at or datetime.utcnow()) > sla_dl
    rows.append({"ticket_id":f"TKT-{str(i).zfill(4)}","customer_name":f"Employee_{random.randint(100,999)}",
                 "department":dept,"category":cat,"priority":pri,"status":stat,
                 "description":f"{cat} issue reported by {dept} department",
                 "assigned_agent":agent,
                 "created_at":created.strftime("%Y-%m-%d %H:%M:%S"),
                 "resolved_at":res_at.strftime("%Y-%m-%d %H:%M:%S") if res_at else "",
                 "sla_deadline":sla_dl.strftime("%Y-%m-%d %H:%M:%S"),
                 "sla_breached":breached,"resolution_hours":res_hrs or "",
                 "satisfaction_score":random.randint(1,5) if stat in ("Resolved","Closed") else ""})

# inject 15 duplicates
for _ in range(15):
    rows.append(dict(random.choice(rows)))

df = pd.DataFrame(rows).sample(frac=1,random_state=42).reset_index(drop=True)
df.to_csv("tickets_raw.csv", index=False)
print(f"Generated {len(df)} rows (including 15 duplicates) -> tickets_raw.csv")
