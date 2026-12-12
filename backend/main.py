import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from exceptions import register_exception_handlers
from routers import (
    admin,
    annotations,
    auth,
    catalogs,
    search,
    transcripts,
    users,
    videos,
)

init_db()

app = FastAPI(
    title="Video Catalogs API",
    version="1.0.0",
    description="REST API for Video Catalogs application (KTU Saityno taikomųjų programų projektavimas).",
)

_raw_cors = os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
)
_cors_origins = [o.strip() for o in _raw_cors.split(",") if o.strip()]
if "*" in _cors_origins:
    _cors_origins = ["*"]
    _cors_allow_credentials = False
else:
    _cors_allow_credentials = True

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=_cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)


# Router structure from: https://fastapi.tiangolo.com/tutorial/bigger-applications/
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(catalogs.router, tags=["Catalogs"])
app.include_router(videos.router, tags=["Videos"])
app.include_router(annotations.router, tags=["Annotations"])
app.include_router(transcripts.router, tags=["Transcripts"])
app.include_router(search.router, tags=["Search"])
app.include_router(users.router, tags=["Users"])
app.include_router(admin.router, tags=["Admin"])


@app.get("/health", tags=["System"], summary="Health check probe")
async def health():
    return {"status": "healthy"}
