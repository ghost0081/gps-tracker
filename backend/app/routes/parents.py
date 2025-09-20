from fastapi import APIRouter
from ..models.schemas import ParentCreate, ParentUpdate
from ..services.parents_service import ParentsService

router = APIRouter()
service = ParentsService()


@router.get("")
def list_parents():
	return service.list()


@router.post("")
def create_parent(payload: ParentCreate):
	return service.create(payload.model_dump(exclude_unset=True))


@router.put("/{parent_id}")
def update_parent(parent_id: str, payload: ParentUpdate):
	return service.update(parent_id, payload.model_dump(exclude_unset=True))


@router.delete("/{parent_id}")
def delete_parent(parent_id: str):
	service.delete(parent_id)
	return {"ok": True}


@router.get("/{parent_id}/children")
def get_children(parent_id: str):
	return service.get_children(parent_id)


