from typing import Optional
from supabase import Client
from gotrue.errors import AuthApiError
from passlib.hash import pbkdf2_sha256
from ..core.supabase_client import get_service_client


class AuthService:
	def __init__(self, client: Optional[Client] = None) -> None:
		self.client = client or get_service_client()

	def _ensure_profile(self, auth_user_id: str, name: str, email: str, role: str, password_hash: str | None = None):
		resp = self.client.postgrest.rpc(
			"ensure_user_profile",
			{"p_auth_user_id": auth_user_id, "p_name": name, "p_email": email, "p_role": role},
		).execute()
		data = resp.data
		if isinstance(data, list):
			data = data[0] if data else None
		if data and password_hash:
			self.client.table("users").update({"password_hash": password_hash}).filter("id", "eq", data.get("id")).execute()
		return data

	def _get_parent_by_user_id(self, user_id: str):
		res = self.client.table("parents").select("*").filter("user_id", "eq", user_id).limit(1).execute()
		return res.data[0] if res.data else None

	def signup(self, email: str, password: str, name: str, role: str):
		password_hash = pbkdf2_sha256.hash(password)
		# 1) If user exists, attempt sign-in with provided password
		existing = None
		try:
			existing_res = self.client.auth.admin.get_user_by_email(email)
			existing = existing_res.user
		except Exception:
			pass

		auth_user = None
		if existing is not None:
			try:
				login_res = self.client.auth.sign_in_with_password({"email": email, "password": password})
				auth_user = login_res.user
			except AuthApiError:
				raise ValueError("Email already registered with a different password. Please log in instead.")
		else:
			try:
				admin_res = self.client.auth.admin.create_user({
					"email": email,
					"password": password,
					"email_confirm": True,
					"user_metadata": {"role": role, "name": name},
				})
				auth_user = admin_res.user
			except AuthApiError as e:
				message = getattr(e, "message", str(e))
				raise ValueError(f"Auth error: {message}")

		if auth_user is None:
			raise ValueError("Failed to create or load auth user")

		profile = self._ensure_profile(str(auth_user.id), name, email, role, password_hash=password_hash)

		parent_row = None
		if role == "parent" and profile and isinstance(profile, dict):
			existing_parent = self._get_parent_by_user_id(profile.get("id"))
			if existing_parent is None:
				parent_insert = (
					self.client.table("parents")
					.insert({"name": name, "user_id": profile.get("id"), "contact_info": None, "password_hash": password_hash})
					.select("*")
					.single()
					.execute()
				)
				parent_row = parent_insert.data
			else:
				parent_row = existing_parent

		return {
			"auth_user_id": str(auth_user.id),
			"profile": profile,
			"role": role,
			"parent": parent_row,
		}

	def login(self, email: str, password: str):
		# First, try Supabase Auth (source of truth)
		try:
			res = self.client.auth.sign_in_with_password({"email": email, "password": password})
			user = res.user
			if user is not None and res.session is not None:
				profile_resp = (
					self.client.table("users")
					.select("*")
					.filter("auth_user_id", "eq", str(user.id))
					.limit(1)
					.execute()
				)
				role = None
				parent = None
				if profile_resp.data:
					role = profile_resp.data[0].get("role")
					if role == "parent":
						parent = self._get_parent_by_user_id(profile_resp.data[0].get("id"))
				return {"session": res.session, "user": user, "role": role, "parent": parent}
		except AuthApiError:
			pass

		# Fallback: authenticate against local users.password_hash
		user_row_resp = (
			self.client.table("users")
			.select("*")
			.filter("email", "eq", email)
			.limit(1)
			.execute()
		)
		if not user_row_resp.data:
			raise ValueError("Invalid email or password")
		user_row = user_row_resp.data[0]
		stored_hash = user_row.get("password_hash")
		if not stored_hash or not pbkdf2_sha256.verify(password, stored_hash):
			raise ValueError("Invalid email or password")

		role = user_row.get("role")
		parent = None
		if role == "parent":
			parent = self._get_parent_by_user_id(user_row.get("id"))
		return {"session": None, "user": {"email": email, "id": user_row.get("auth_user_id")}, "role": role, "parent": parent}

	def get_me_profile(self, auth_user_id: str):
		res = (
			self.client.table("users")
			.select("*")
			.filter("auth_user_id", "eq", auth_user_id)
			.limit(1)
			.execute()
		)
		return res.data[0] if res.data else None
