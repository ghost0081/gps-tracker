from fastapi import APIRouter
from ..models.schemas import ClassCreate, ClassUpdate
from ..services.classes_service import ClassesService

router = APIRouter()
service = ClassesService()


@router.get("")
def list_classes():
	return service.list()


@router.post("")
def create_class(payload: ClassCreate):
	return service.create(payload.model_dump(exclude_unset=True))


@router.put("/{class_id}")
def update_class(class_id: str, payload: ClassUpdate):
	return service.update(class_id, payload.model_dump(exclude_unset=True))


@router.delete("/{class_id}")
def delete_class(class_id: str):
	service.delete(class_id)
	return {"ok": True}


