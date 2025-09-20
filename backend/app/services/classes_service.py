from typing import Optional, Dict, Any, List
from supabase import Client
from ..core.supabase_client import get_service_client


class ClassesService:
	def __init__(self, client: Optional[Client] = None) -> None:
		self.client = client or get_service_client()

	def list(self) -> List[Dict[str, Any]]:
		res = self.client.table("classes").select("*").order("class_name").execute()
		return res.data or []

	def create(self, payload: Dict[str, Any]) -> Dict[str, Any]:
		res = self.client.table("classes").insert(payload).select("*").single().execute()
		return res.data

	def update(self, class_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
		res = (
			self.client.table("classes")
			.update(payload)
			.filter("id", "eq", class_id)
			.select("*")
			.single()
			.execute()
		)
		return res.data

	def delete(self, class_id: str) -> None:
		self.client.table("classes").delete().filter("id", "eq", class_id).execute()


