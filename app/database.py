import hashlib, uuid
from datetime import datetime, timedelta

def gen_id(): return str(uuid.uuid4())
def now_iso(): return datetime.utcnow().isoformat()

def hash_pwd(p): return hashlib.sha256(p.encode()).hexdigest()
def verify_pwd(plain, hashed): return hash_pwd(plain) == hashed

CATEGORIES = [
    {"id":"cat1","name":"Billing Issues"},
    {"id":"cat2","name":"Service Disruption"},
    {"id":"cat3","name":"Product Defects"},
    {"id":"cat4","name":"Technical Problems"},
    {"id":"cat5","name":"Delivery Delays"},
    {"id":"cat6","name":"Account Issues"},
    {"id":"cat7","name":"Customer Service"},
]
SLA_HOURS = {"Critical":4,"High":24,"Medium":72,"Low":168}

USERS = [
    {"id":"u1","name":"System Admin","email":"admin@helpdesk.com",
     "password":hash_pwd("admin123"),"role":"admin","active":True},
    {"id":"u2","name":"Alex Agent","email":"agent@helpdesk.com",
     "password":hash_pwd("agent123"),"role":"agent","active":True},
    {"id":"u3","name":"Sam Supervisor","email":"supervisor@helpdesk.com",
     "password":hash_pwd("super123"),"role":"supervisor","active":True},
    {"id":"u4","name":"John Customer","email":"customer@helpdesk.com",
     "password":hash_pwd("cust123"),"role":"customer","active":True},
]

_n = datetime.utcnow()
COMPLAINTS = [
    {"id":"CMP-0001","customer_id":"u4","customer_name":"John Customer",
     "category_id":"cat1","category_name":"Billing Issues","priority":"High",
     "status":"Open","description":"I was charged twice for my monthly subscription.",
     "assigned_to":None,"assigned_name":None,
     "created_at":(_n-timedelta(days=3)).isoformat(),
     "updated_at":(_n-timedelta(days=3)).isoformat(),
     "sla_deadline":(_n-timedelta(days=1)).isoformat(),
     "sla_breached":True,"resolution":None,"contact_email":"","contact_phone":""},
    {"id":"CMP-0002","customer_id":"u4","customer_name":"John Customer",
     "category_id":"cat4","category_name":"Technical Problems","priority":"Medium",
     "status":"In Progress","description":"App crashes on account details screen.",
     "assigned_to":"u2","assigned_name":"Alex Agent",
     "created_at":(_n-timedelta(days=2)).isoformat(),
     "updated_at":(_n-timedelta(days=1)).isoformat(),
     "sla_deadline":(_n+timedelta(days=1)).isoformat(),
     "sla_breached":False,"resolution":None,"contact_email":"","contact_phone":""},
    {"id":"CMP-0003","customer_id":"u4","customer_name":"John Customer",
     "category_id":"cat2","category_name":"Service Disruption","priority":"Critical",
     "status":"Escalated","description":"Internet service down for 12 hours affecting business.",
     "assigned_to":"u2","assigned_name":"Alex Agent",
     "created_at":(_n-timedelta(days=1)).isoformat(),
     "updated_at":(_n-timedelta(hours=2)).isoformat(),
     "sla_deadline":(_n-timedelta(hours=1)).isoformat(),
     "sla_breached":True,"resolution":None,"contact_email":"","contact_phone":""},
    {"id":"CMP-0004","customer_id":"u4","customer_name":"John Customer",
     "category_id":"cat5","category_name":"Delivery Delays","priority":"Low",
     "status":"Resolved","description":"Order #45678 not delivered on Monday.",
     "assigned_to":"u2","assigned_name":"Alex Agent",
     "created_at":(_n-timedelta(days=5)).isoformat(),
     "updated_at":(_n-timedelta(days=1)).isoformat(),
     "sla_deadline":(_n+timedelta(days=2)).isoformat(),
     "sla_breached":False,"resolution":"Order redelivered. Customer confirmed receipt.",
     "contact_email":"","contact_phone":""},
]
HISTORY = [
    {"id":gen_id(),"complaint_id":"CMP-0002","updated_by":"Alex Agent",
     "old_status":"Open","new_status":"Assigned","note":"Assigned to agent.",
     "updated_at":(_n-timedelta(days=1)).isoformat()},
    {"id":gen_id(),"complaint_id":"CMP-0002","updated_by":"Alex Agent",
     "old_status":"Assigned","new_status":"In Progress","note":"Investigation started.",
     "updated_at":(_n-timedelta(hours=4)).isoformat()},
    {"id":gen_id(),"complaint_id":"CMP-0003","updated_by":"Alex Agent",
     "old_status":"Open","new_status":"Escalated","note":"SLA breached. Escalating.",
     "updated_at":(_n-timedelta(hours=2)).isoformat()},
    {"id":gen_id(),"complaint_id":"CMP-0004","updated_by":"Alex Agent",
     "old_status":"In Progress","new_status":"Resolved","note":"Issue resolved.",
     "updated_at":(_n-timedelta(days=1)).isoformat()},
]
FEEDBACK = []

def next_complaint_id():
    nums = [int(c["id"].split("-")[1]) for c in COMPLAINTS]
    return f"CMP-{str(max(nums)+1).zfill(4)}" if nums else "CMP-0001"
