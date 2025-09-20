from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Any
from datetime import date


# Auth
class SignupRequest(BaseModel):
	name: str
	email: EmailStr
	password: str
	role: str = Field(pattern=r"^(student|parent|admin)$")


class LoginRequest(BaseModel):
	email: EmailStr
	password: str


class UserProfile(BaseModel):
	id: str
	auth_user_id: str
	name: str
	email: EmailStr
	role: str


# Classes
class ClassCreate(BaseModel):
	class_name: str
	section: str


class ClassUpdate(BaseModel):
	class_name: Optional[str] = None
	section: Optional[str] = None


# Parents
class ParentCreate(BaseModel):
	name: str
	user_id: str
	contact_info: Optional[Any] = None


class ParentUpdate(BaseModel):
	name: Optional[str] = None
	contact_info: Optional[Any] = None


# Students
class StudentCreate(BaseModel):
	name: str
	class_id: Optional[str] = None
	parent_id: str
	dob: Optional[date] = None
	admission_no: str


class StudentUpdate(BaseModel):
	name: Optional[str] = None
	class_id: Optional[str] = None
	parent_id: Optional[str] = None
	dob: Optional[date] = None
	admission_no: Optional[str] = None

