"""
FastAPI application for America's Got Talent Voting System
"""
from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn
from typing import Optional

from app.database import init_db, get_db
from app.routes import votes, candidates, verification
from app.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup"""
    init_db()
    yield

app = FastAPI(
    title="America's Got Talent Voting API",
    description="Secure voting system with fraud detection",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(votes.router, prefix="/api", tags=["votes"])
app.include_router(candidates.router, prefix="/api", tags=["candidates"])
app.include_router(verification.router, prefix="/api", tags=["verification"])

@app.get("/")
async def root():
    return {"message": "America's Got Talent Voting API", "version": "1.0.0"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

