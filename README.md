# Prodapt Helpdesk 3.0 — Phase 2
## FastAPI + OpenAI GPT-4o + Python ETL Pipeline
### No Node.js Required — Pure Python

---

## Project Structure
```
helpdesk/
├── main.py                    ← FastAPI entry point (run this)
├── requirements.txt           ← All Python dependencies
├── .env.example               ← Copy to .env and add your OpenAI key
├── app/
│   ├── database.py            ← In-memory DB with seed data
│   ├── auth.py                ← JWT authentication
│   ├── routes/
│   │   ├── auth.py            ← Login / Register / Logout
│   │   ├── dashboard.py       ← Dashboard page
│   │   ├── complaints.py      ← Ticket CRUD + workflow
│   │   ├── users_routes.py    ← User management (admin)
│   │   ├── ai_routes.py       ← OpenAI GPT-4o features
│   │   ├── etl_routes.py      ← ETL analytics API
│   │   └── pages.py           ← ETL dashboard page
│   └── templates/pages/
│       ├── login.html         ← Auth page
│       ├── dashboard.html     ← Main dashboard
│       ├── tickets.html       ← Ticket list
│       ├── ticket_detail.html ← Ticket view + AI chat
│       ├── new_ticket.html    ← Submit ticket + AI classify
│       ├── users.html         ← User management
│       └── etl_dashboard.html ← ETL analytics dashboard
└── etl/
    ├── etl_pipeline.py        ← Python ETL (Extract/Transform/Load)
    ├── requirements.txt       ← pandas only
    └── datasets/
        ├── generate_dataset.py← Generates 265 sample tickets
        └── tickets_raw.csv    ← Raw CSV dataset (265 rows, 15 dupes)
    └── output/                ← Auto-created by ETL
        ├── tickets_cleaned.csv← 250 cleaned rows
        ├── analytics.json     ← All aggregates
        └── etl_run_log.json   ← ETL run metadata
```

---

## ETL Workflow
```
EXTRACT  → Read tickets_raw.csv (265 rows)
TRANSFORM→ Remove 15 duplicates, normalize text,
           fix invalid values, recompute SLA,
           add derived columns (month/week/year)
LOAD     → Write tickets_cleaned.csv + analytics.json
```

---

## Step-by-Step Setup

### Step 1: Check Python
```
python --version   # Need 3.8+
```

### Step 2: Unzip Project
```
unzip helpdesk-fastapi-phase2.zip
cd helpdesk
```

### Step 3: Install Python Packages
```
pip install -r requirements.txt
```
If pip fails, use:
```
python -m pip install -r requirements.txt
```

### Step 4: Install ETL Package
```
python -m pip install pandas
```

### Step 5: Run ETL Pipeline (generate analytics data)
```
cd etl
python etl_pipeline.py
cd ..
```
You should see: ETL COMPLETE ✅ with 265→250 rows

### Step 6: Add OpenAI API Key
```
copy .env.example .env        (Windows)
cp .env.example .env          (Mac/Linux)
```
Open .env in Notepad and set:
```
OPENAI_API_KEY=sk-your-key-here
```

### Step 7: Start the Application
```
python main.py
```
You should see:
```
Prodapt Helpdesk 3.0 — Phase 2
URL: http://localhost:8000
```

### Step 8: Open Browser
```
http://localhost:8000
```

---

## Demo Accounts

| Role | Email | Password |
|---|---|---|
| Admin | admin@helpdesk.com | admin123 |
| Agent | agent@helpdesk.com | agent123 |
| Supervisor | supervisor@helpdesk.com | super123 |
| Customer | customer@helpdesk.com | cust123 |

---

## Troubleshooting

| Problem | Fix |
|---|---|
| ModuleNotFoundError | Run: python -m pip install -r requirements.txt |
| Port 8000 in use | Edit main.py, change port=8000 to port=8001 |
| OpenAI 401 error | Check OPENAI_API_KEY in .env file |
| ETL data not found | Run: cd etl && python etl_pipeline.py |
| python not found | Use: py main.py (Windows) |
