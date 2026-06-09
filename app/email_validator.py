from pydantic import BaseModel, EmailStr

class emailvalidate(BaseModel):
    name: str
    email: EmailStr