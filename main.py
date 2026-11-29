from fastapi import FastAPI
from pydantic import BaseModel, EmailStr   
from schema.login_and_signup_schema import UserLoginSchema
import uvicorn
app=FastAPI()

@app.post("/login")
def login(user: UserLoginSchema):
    email=user.email
    password=user.password

    return {"email": email, "password": password}





