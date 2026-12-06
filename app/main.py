from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.api_v1 import users, tournaments, teams

app = FastAPI(title="Lyceum 5 Stavropol Events API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(tournaments.router)
app.include_router(teams.router)

FRONTEND_DIR = Path(__file__).parent / "static"

@app.get("/{full_path:path}", include_in_schema=False)
async def serve_frontend(full_path: str):
    file_path = (FRONTEND_DIR / full_path).resolve()

    if (
        FRONTEND_DIR.resolve() in file_path.parents
        and file_path.is_file()
    ):
        return FileResponse(file_path)

    return FileResponse(FRONTEND_DIR / "index.html")