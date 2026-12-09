from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from worksphere.api.health import router as health_router
from worksphere.api.v1.audit_logs import router as audit_logs_router
from worksphere.api.v1.auth import router as auth_router
from worksphere.api.v1.organizations import router as organizations_router
from worksphere.api.v1.projects import router as projects_router
from worksphere.api.v1.tasks import router as tasks_router
from worksphere.core.config import settings

app = FastAPI(
    title="WorkSphere API",
    description="Backend API for the WorkSphere project and workflow management platform.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip() for origin in settings.cors_allowed_origins.split(",") if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(auth_router, prefix="/api/v1")
app.include_router(organizations_router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
app.include_router(tasks_router, prefix="/api/v1")
app.include_router(audit_logs_router, prefix="/api/v1")
