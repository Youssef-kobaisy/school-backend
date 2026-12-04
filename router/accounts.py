from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, field_validator

from auth import SUPERADMIN_EMAIL, require_admin
from database.accounts import create_account, delete_account, list_accounts, update_account_password

router = APIRouter(
    prefix="/accounts",
    tags=["Accounts"],
    dependencies=[Depends(require_admin)],
)


class AccountCreate(BaseModel):
    email: EmailStr
    name: str = Field(..., min_length=1, max_length=200)
    password: str = Field(..., min_length=12, max_length=256)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Account name cannot be blank")
        return normalized

    @field_validator("email")
    @classmethod
    def limit_email_length(cls, value: EmailStr) -> EmailStr:
        if len(str(value)) > 200:
            raise ValueError("Email address must be at most 200 characters")
        return value


class AccountPasswordReset(BaseModel):
    password: str = Field(..., min_length=12, max_length=256)


@router.get("/")
def read_accounts():
    return {"status": "success", "accounts": list_accounts()}


@router.post("/", status_code=201)
def add_account(payload: AccountCreate):
    result = create_account(
        email=str(payload.email).lower(),
        password=payload.password,
        teacher_name=payload.name.strip(),
    )
    if result.get("status") != "success":
        raise HTTPException(status_code=409, detail=result.get("message", "Could not create account"))
    return result


@router.delete("/{email}")
def remove_account(email: EmailStr):
    normalized_email = str(email).lower()
    if normalized_email == SUPERADMIN_EMAIL:
        raise HTTPException(status_code=400, detail="The system owner account cannot be deleted")
    if not delete_account(normalized_email):
        raise HTTPException(status_code=404, detail="Account not found")
    return {"status": "success"}


@router.put("/{email}/password")
def reset_account_password(
    email: EmailStr,
    payload: AccountPasswordReset,
    user=Depends(require_admin),
):
    normalized_email = str(email).lower()
    if normalized_email == user["email"].lower():
        raise HTTPException(
            status_code=400,
            detail="Use the account settings page to change your own password",
        )
    if not update_account_password(normalized_email, payload.password):
        raise HTTPException(status_code=404, detail="Account not found")
    return {"status": "success"}
