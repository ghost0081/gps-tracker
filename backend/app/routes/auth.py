from fastapi import APIRouter, HTTPException, status
from ..models.schemas import SignupRequest, LoginRequest
from ..services.auth_service import AuthService

router = APIRouter()
service = AuthService()


@router.post("/signup")
def signup(payload: SignupRequest):
	try:
		result = service.signup(email=payload.email, password=payload.password, name=payload.name, role=payload.role)
		return result
	except ValueError as e:
		msg = str(e)
		if "already registered" in msg:
			raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg)
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to sign up: {e}")


@router.post("/login")
def login(payload: LoginRequest):
	try:
		result = service.login(email=payload.email, password=payload.password)
		if result.get("user") is None and result.get("session") is None:
			raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
		return result
	except HTTPException:
		raise
	except ValueError as e:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to log in: {e}")
