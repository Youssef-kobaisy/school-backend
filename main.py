import logging
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from pydantic import BaseModel, EmailStr, Field

load_dotenv(Path(__file__).with_name(".env"))

from database.accounts import account_session_version, update_account_password
from database.database_login import login_user
from auth import require_login, role_for_email
from router.accounts import router as accounts_router
from router.lookups import router as lookups_router
from router.violations import router as students_violations_router
from router.reports import router as reports_router

session_secret = os.getenv("SESSION_SECRET")
if not session_secret:
    if os.getenv("APP_ENV", "development").lower() == "production":
        raise RuntimeError("SESSION_SECRET must be set in production")
    session_secret = secrets.token_urlsafe(32)
    logging.getLogger(__name__).warning(
        "SESSION_SECRET is unset; using a temporary development key"
    )

app = FastAPI(
    title="السويدي الدولية للتكنولوجيا التطبيقية",
    version="1.0.0",
)
app.add_middleware(
    SessionMiddleware,
    secret_key=session_secret,
    max_age=None,
    same_site="lax",
    https_only=os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true",
)
app.mount(
    "/assets",
    StaticFiles(directory=Path(__file__).with_name("assets")),
    name="assets",
)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., max_length=256)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=256)
    new_password: str = Field(..., min_length=1, max_length=256)


@app.get("/")
def root():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/manifest.webmanifest", include_in_schema=False)
def app_manifest():
    return FileResponse(
        Path(__file__).with_name("manifest.webmanifest"),
        media_type="application/manifest+json",
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/service-worker.js", include_in_schema=False)
def service_worker():
    return FileResponse(
        Path(__file__).with_name("service-worker.js"),
        media_type="application/javascript",
        headers={
            "Cache-Control": "no-cache",
            "Service-Worker-Allowed": "/",
        },
    )


@app.get("/health")
def health():
    return {"status": "ok", "service": "School Backend API"}


@app.post("/login")
def login(credentials: LoginRequest, request: Request):
    try:
        result = login_user(credentials.email, credentials.password)
    except RuntimeError as error:
        if str(error).startswith("Missing database configuration:"):
            raise HTTPException(status_code=503, detail=str(error)) from error
        raise
    if result.get("status") != "success":
        raise HTTPException(status_code=401, detail=result.get("message", "Invalid credentials"))
    user = result["user"]
    request.session.clear()
    request.session["user"] = user["email"]
    request.session["name"] = user["name"]
    request.session["session_version"] = user["session_version"]
    return {
        "status": "success",
        "user": {
            "email": user["email"],
            "name": user["name"],
            "role": role_for_email(user["email"]),
        },
    }


@app.get("/session")
def session_status(request: Request):
    user = request.session.get("user")
    session_version = account_session_version(user) if user else None
    if user and (
        session_version is None
        or request.session.get("session_version") != session_version
    ):
        request.session.clear()
        user = None
    return {
        "authenticated": bool(user),
        "user": (
            {
                "email": user,
                "name": request.session.get("name", user),
                "role": role_for_email(user),
            }
            if user
            else None
        ),
    }


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"status": "success"}


@app.post("/profile/password")
def change_own_password(
    payload: PasswordChangeRequest,
    request: Request,
    user=Depends(require_login),
):
    if not update_account_password(
        user["email"],
        payload.new_password,
        current_password=payload.current_password,
    ):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    request.session.clear()
    return {"status": "success", "reauthenticate": True}


app.include_router(students_violations_router)
app.include_router(lookups_router)
app.include_router(accounts_router)
app.include_router(reports_router)

