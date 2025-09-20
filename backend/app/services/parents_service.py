from typing import Optional, Dict, Any, List
from supabase import Client
from ..core.supabase_client import get_service_client


class ParentsService:
	def __init__(self, client: Optional[Client] = None) -> None:
		self.client = client or get_service_client()

	def list(self) -> List[Dict[str, Any]]:
		res = (
			self.client.table("parents")
			.select("*, users:user_id(id, name, email, role)")
			.order("name")
			.execute()
		)
		return res.data or []

	def create(self, payload: Dict[str, Any]) -> Dict[str, Any]:
		res = (
			self.client.table("parents")
			.insert(payload)
			.select("*")
			.single()
			.execute()
		)
		return res.data

	def update(self, parent_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
		res = (
			self.client.table("parents")
			.update(payload)
			.filter("id", "eq", parent_id)
			.select("*")
			.single()
			.execute()
		)
		return res.data

	def delete(self, parent_id: str) -> None:
		self.client.table("parents").delete().filter("id", "eq", parent_id).execute()

	def get_children(self, parent_id: str) -> List[Dict[str, Any]]:
		res = (
			self.client.table("students")
			.select("*")
			.filter("parent_id", "eq", parent_id)
			.order("name")
			.execute()
		)
		return res.data or []

