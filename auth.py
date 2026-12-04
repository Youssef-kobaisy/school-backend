import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request


load_dotenv(Path(__file__).with_name(".env"))
SUPERADMIN_EMAIL = os.getenv("SUPERADMIN_EMAIL", "youssefcoder68@gmail.com").lower()
PRINCIPAL_EMAIL = os.getenv("PRINCIPAL_EMAIL", "sowilam@sewedy.com.eg").lower()


def role_for_email(email: str) -> str:
    normalized = email.lower()
    if normalized == SUPERADMIN_EMAIL:
        return "admin"
    if normalized == PRINCIPAL_EMAIL:
        return "principal"
    return "specialist"


def require_login(request: Request):
    email = request.session.get("user")
    if not email:
        raise HTTPException(status_code=401, detail="Please sign in to continue")
    from database.accounts import account_session_version

    session_version = account_session_version(email)
    if session_version is None or request.session.get("session_version") != session_version:
        request.session.clear()
        raise HTTPException(status_code=401, detail="Your session expired or your password changed")
    return {"email": email, "role": role_for_email(email)}


def require_admin(user=Depends(require_login)):
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only the system owner can manage accounts")
    return user
