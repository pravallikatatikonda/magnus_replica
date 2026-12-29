from pydantic import BaseModel, EmailStr
from datetime import date
from typing import Optional, List


class EmployeeCreate(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    mobile_number: str
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    address: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    skills: List[str] = []


class EmployeeUpdate(EmployeeCreate):
    pass


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    username: str
    password: str