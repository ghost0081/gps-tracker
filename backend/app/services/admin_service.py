from typing import Optional, Dict, Any
from supabase import Client
from gotrue.errors import AuthApiError
from passlib.hash import pbkdf2_sha256
from ..core.supabase_client import get_service_client


class AdminService:
	def __init__(self, client: Optional[Client] = None) -> None:
		self.client = client or get_service_client()

	def _ensure_profile(self, auth_user_id: str, name: str, email: str, role: str) -> Dict[str, Any] | None:
		resp = self.client.postgrest.rpc(
			"ensure_user_profile",
			{"p_auth_user_id": auth_user_id, "p_name": name, "p_email": email, "p_role": role},
		).execute()
		data = resp.data
		if isinstance(data, list):
			data = data[0] if data else None
		return data

	def create_parent(self, name: str, email: str, password: str, phone_number: Optional[str] = None) -> Dict[str, Any]:
		password_hash = pbkdf2_sha256.hash(password)
		
		# Check if user already exists
		try:
			existing_user = self.client.auth.admin.get_user_by_email(email)
			if existing_user:
				print(f"User already exists: {existing_user.id}")  # Debug log
				auth_user = existing_user
			else:
				raise Exception("User not found")
		except Exception:
			# User doesn't exist, create new one
			try:
				print(f"Creating auth user for parent: {email}")  # Debug log
				admin_res = self.client.auth.admin.create_user({
					"email": email,
					"password": password,
					"email_confirm": True,
					"user_metadata": {"role": "parent", "name": name},
				})
				print(f"Auth user created successfully: {admin_res.user.id}")  # Debug log
				auth_user = admin_res.user
			except AuthApiError as e:
				print(f"AuthApiError: {str(e)}")  # Debug log
				raise ValueError(getattr(e, "message", str(e)))
		
		if auth_user is None:
			raise ValueError("Failed to get/create auth user")
		
		print(f"Creating user profile for: {auth_user.id}")  # Debug log
		profile = self._ensure_profile(str(auth_user.id), name, email, "parent")
		if not profile:
			raise ValueError("Failed to upsert profile")
		
		print(f"Updating users table with password hash")  # Debug log
		# update users.password_hash
		self.client.table("users").update({"password_hash": password_hash}).filter("id", "eq", profile.get("id")).execute()
		
		# Check if parent already exists
		existing_parent = self.client.table("parents").select("*").eq("user_id", profile.get("id")).execute()
		if existing_parent.data:
			print(f"Parent already exists: {existing_parent.data[0]['id']}")  # Debug log
			return {"profile": profile, "parent": existing_parent.data[0]}
		
		# insert parents
		parent_data = {"name": name, "user_id": profile.get("id"), "contact_info": None, "password_hash": password_hash}
		if phone_number:
			parent_data["phone_number"] = phone_number
		
		print(f"Inserting parent data: {parent_data}")  # Debug log
		try:
			parent_insert = (
				self.client.table("parents")
				.insert(parent_data)
				.select("*")
				.single()
				.execute()
			)
			print(f"Parent inserted successfully: {parent_insert.data}")  # Debug log
		except Exception as e:
			print(f"Error inserting parent: {str(e)}")  # Debug log
			raise ValueError(f"Failed to insert parent: {str(e)}")
		
		return {"profile": profile, "parent": parent_insert.data}

	def create_student(self, name: str, email: str, password: str, admission_no: str, parent_id: str, class_id: Optional[str] = None) -> Dict[str, Any]:
		password_hash = pbkdf2_sha256.hash(password)
		
		# Check if user already exists
		try:
			existing_user = self.client.auth.admin.get_user_by_email(email)
			if existing_user:
				print(f"Student user already exists: {existing_user.id}")  # Debug log
				auth_user = existing_user
			else:
				raise Exception("User not found")
		except Exception:
			# User doesn't exist, create new one
			try:
				print(f"Creating auth user for student: {email}")  # Debug log
				admin_res = self.client.auth.admin.create_user({
					"email": email,
					"password": password,
					"email_confirm": True,
					"user_metadata": {"role": "student", "name": name},
				})
				print(f"Student auth user created successfully: {admin_res.user.id}")  # Debug log
				auth_user = admin_res.user
			except AuthApiError as e:
				print(f"AuthApiError for student: {str(e)}")  # Debug log
				raise ValueError(getattr(e, "message", str(e)))
		
		if auth_user is None:
			raise ValueError("Failed to get/create auth user")
		
		print(f"Creating student profile for: {auth_user.id}")  # Debug log
		profile = self._ensure_profile(str(auth_user.id), name, email, "student")
		if not profile:
			raise ValueError("Failed to upsert profile")
		
		self.client.table("users").update({"password_hash": password_hash}).filter("id", "eq", profile.get("id")).execute()
		
		# Check if student already exists
		existing_student = self.client.table("students").select("*").eq("user_id", profile.get("id")).execute()
		if existing_student.data:
			print(f"Student already exists: {existing_student.data[0]['id']}")  # Debug log
			return {"profile": profile, "student": existing_student.data[0]}
		
		student_payload: Dict[str, Any] = {
			"name": name, 
			"admission_no": admission_no, 
			"password_hash": password_hash,
			"parent_id": parent_id,
			"linked_parent_id": parent_id  # Add bidirectional linking
		}
		if class_id:
			student_payload["class_id"] = class_id
		
		print(f"Inserting student data: {student_payload}")  # Debug log
		try:
			student_insert = (
				self.client.table("students")
				.insert(student_payload)
				.select("*")
				.single()
				.execute()
			)
			print(f"Student inserted successfully: {student_insert.data}")  # Debug log
		except Exception as e:
			print(f"Error inserting student: {str(e)}")  # Debug log
			raise ValueError(f"Failed to insert student: {str(e)}")
		
		# Establish bidirectional linking (now always required)
		if student_insert.data:
			student_id = student_insert.data.get("id")
			if student_id:
				print(f"Establishing bidirectional linking between parent {parent_id} and student {student_id}")  # Debug log
				try:
					# Use the SQL function to maintain bidirectional linking
					self.client.postgrest.rpc(
						"link_parent_student",
						{"p_parent_id": parent_id, "p_student_id": student_id}
					).execute()
					print(f"Bidirectional linking established successfully")  # Debug log
				except Exception as e:
					print(f"Error establishing bidirectional linking: {str(e)}")  # Debug log
					# Don't fail the whole operation if linking fails
		
		return {"profile": profile, "student": student_insert.data}
	
	def link_parent_student(self, parent_id: str, student_id: str) -> Dict[str, Any]:
		"""Link an existing parent with an existing student using bidirectional UUID linking"""
		try:
			# Use the SQL function to maintain bidirectional linking
			self.client.postgrest.rpc(
				"link_parent_student",
				{"p_parent_id": parent_id, "p_student_id": student_id}
			).execute()
			
			# Get updated records to return
			parent_result = self.client.table("parents").select("*").eq("id", parent_id).single().execute()
			student_result = self.client.table("students").select("*").eq("id", student_id).single().execute()
			
			return {
				"parent": parent_result.data,
				"student": student_result.data,
				"message": "Successfully linked parent and student"
			}
		except Exception as e:
			raise ValueError(f"Failed to link parent and student: {str(e)}")
	
	def unlink_parent_student(self, parent_id: str, student_id: str) -> Dict[str, Any]:
		"""Unlink a parent from a student"""
		try:
			# Use the SQL function to remove bidirectional linking
			self.client.postgrest.rpc(
				"unlink_parent_student",
				{"p_parent_id": parent_id, "p_student_id": student_id}
			).execute()
			
			return {"message": "Successfully unlinked parent and student"}
		except Exception as e:
			raise ValueError(f"Failed to unlink parent and student: {str(e)}")
	
	def get_parent_children(self, parent_id: str) -> Dict[str, Any]:
		"""Get all students linked to a specific parent"""
		try:
			# Get parent info
			parent_result = self.client.table("parents").select("*").eq("id", parent_id).single().execute()
			
			# Get linked students using the linked_student_ids array
			parent_data = parent_result.data
			linked_student_ids = parent_data.get("linked_student_ids", [])
			
			students = []
			if linked_student_ids:
				students_result = self.client.table("students").select("*, classes(*)").in_("id", linked_student_ids).execute()
				students = students_result.data
			
			return {
				"parent": parent_data,
				"children": students
			}
		except Exception as e:
			raise ValueError(f"Failed to get parent children: {str(e)}")
