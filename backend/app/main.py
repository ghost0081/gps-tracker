from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes.auth import router as auth_router
from .routes.classes import router as classes_router
from .routes.parents import router as parents_router
from .routes.admin import router as admin_router

app = FastAPI(title="School Management System API", version="1.0.0")

# CORS - adjust origins as needed
app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(classes_router, prefix="/classes", tags=["classes"])
app.include_router(parents_router, prefix="/parents", tags=["parents"])
app.include_router(admin_router, prefix="/admin", tags=["admin"])


@app.get("/health")
async def health():
	return {"status": "ok"}
