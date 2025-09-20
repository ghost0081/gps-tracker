from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
	supabase_url: str = Field(..., alias="SUPABASE_URL")
	supabase_anon_key: str = Field(..., alias="SUPABASE_ANON_KEY")
	supabase_service_role_key: str = Field(..., alias="SUPABASE_SERVICE_ROLE_KEY")
	backend_cors_origins: str | None = Field(None, alias="BACKEND_CORS_ORIGINS")

	# Pydantic v2 configuration
	model_config = SettingsConfigDict(
		env_file=".env",
		case_sensitive=True,
		extra="ignore",  # ignore unrelated env vars like REACT_APP_*
	)


settings = Settings()  # type: ignore[arg-type]
