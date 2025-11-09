from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.repositories.auth_repository import AuthRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.sessions_repository import SessionsRepository
from app.routes import admin_routes, auth_routes, profile_routes, sessions_routes

load_dotenv()  # Load environment variables from .env file


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context for startup and shutdown tasks"""
    # Startup code
    auth_repo = AuthRepository()
    sessions_repo = SessionsRepository()
    profile_repo = ProfileRepository()
    await auth_repo.create_indexes()
    await sessions_repo.create_indexes()
    await profile_repo.create_indexes()
    yield
    # Shutdown code (if needed)
    # e.g., closing database connections


app = FastAPI(title="Auth Service", version="2.0.0", lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_routes.router)
app.include_router(sessions_routes.router)
app.include_router(profile_routes.router)
app.include_router(admin_routes.router)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
