from datetime import datetime, timedelta
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, Cookie
from typing import Optional
from app.database import USERS, verify_pwd

SECRET_KEY = "helpdesk_secret_key_2025_prodapt"
ALGORITHM  = "HS256"

def create_token(uid, role):
    exp = datetime.utcnow() + timedelta(hours=8)
    return jwt.encode({"sub":uid,"role":role,"exp":exp}, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token):
    try: return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except: return {}

def get_user_by_email(email):
    return next((u for u in USERS if u["email"].lower()==email.lower()), None)

def get_user_by_id(uid):
    return next((u for u in USERS if u["id"]==uid), None)

def authenticate(email, password):
    user = get_user_by_email(email)
    if not user or not verify_pwd(password, user["password"]): return None
    return user

def get_current_user(token: Optional[str] = Cookie(default=None, alias="hd_token")):
    if not token: raise HTTPException(status_code=302, headers={"Location":"/login"})
    payload = decode_token(token)
    if not payload: raise HTTPException(status_code=302, headers={"Location":"/login"})
    user = get_user_by_id(payload.get("sub"))
    if not user or not user["active"]:
        raise HTTPException(status_code=302, headers={"Location":"/login"})
    return user

def require_roles(*roles):
    def checker(user=Depends(get_current_user)):
        if user["role"] not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return checker
