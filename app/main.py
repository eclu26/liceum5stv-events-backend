from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api_v1 import users

app = FastAPI(title="Lyceum 5 Stavropol Events API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)

@app.get("/status")
async def status() -> dict:
    return {"status": "ok"}