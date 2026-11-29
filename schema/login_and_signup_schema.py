from fastapi import  FastAPI
from pydantic import BaseModel, EmailStr


class UserLoginSchema(BaseModel):
    email: EmailStr
    password: str



class UserSignupSchema(BaseModel):
    email: EmailStr
    password: str
    confirm_password: str

    



