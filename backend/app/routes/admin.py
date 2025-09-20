from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, EmailStr
from ..services.admin_service import AdminService

router = APIRouter()
service = AdminService()


class CreateParentRequest(BaseModel):
	name: str
	email: EmailStr
	password: str
	phone_number: str | None = None


class CreateStudentRequest(BaseModel):
	name: str
	email: EmailStr
	password: str
	admission_no: str
	parent_id: str  # Now required
	class_id: str | None = None


class LinkParentStudentRequest(BaseModel):
	parent_id: str
	student_id: str


@router.post("/parents")
def create_parent(payload: CreateParentRequest):
	try:
		print(f"Creating parent with data: {payload.dict()}")  # Debug log
		return service.create_parent(name=payload.name, email=payload.email, password=payload.password, phone_number=payload.phone_number)
	except ValueError as e:
		print(f"ValueError in create_parent: {str(e)}")  # Debug log
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
	except Exception as e:
		print(f"Exception in create_parent: {str(e)}")  # Debug log
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to create parent: {e}")


@router.post("/students")
def create_student(payload: CreateStudentRequest):
	try:
		return service.create_student(
			name=payload.name,
			email=payload.email,
			password=payload.password,
			admission_no=payload.admission_no,
			parent_id=payload.parent_id,
			class_id=payload.class_id,
		)
	except ValueError as e:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to create student: {e}")


@router.post("/link-parent-student")
def link_parent_student(payload: LinkParentStudentRequest):
	try:
		return service.link_parent_student(payload.parent_id, payload.student_id)
	except ValueError as e:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to link parent and student: {e}")


@router.delete("/unlink-parent-student")
def unlink_parent_student(payload: LinkParentStudentRequest):
	try:
		return service.unlink_parent_student(payload.parent_id, payload.student_id)
	except ValueError as e:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to unlink parent and student: {e}")


@router.get("/parents/{parent_id}/children")
def get_parent_children(parent_id: str):
	try:
		return service.get_parent_children(parent_id)
	except ValueError as e:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to get parent children: {e}")
