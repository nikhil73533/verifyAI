"""
YouTube Fact Checker — FastAPI Application
Chat-based claim extraction and verification platform.
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import analyze, status, results, auth, chat, evidence, claims
from app.db.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)

app = FastAPI(
    title="Claim Verification Platform API",
    description="Extract and verify factual claims from YouTube videos, text, and documents.",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()
    # Ensure FAISS index directory exists
    import os
    os.makedirs("uploads/faiss_index", exist_ok=True)


@app.get("/health")
def health():
    return {"status": "ok", "version": "3.0.0"}


PREFIX = "/api/v1"

# Auth endpoints
app.include_router(auth.router, prefix=f"{PREFIX}/auth", tags=["Authentication"])

# Chat endpoints
app.include_router(chat.router, prefix=f"{PREFIX}/chat", tags=["Chat"])

# Evidence upload endpoints
app.include_router(evidence.router, prefix=f"{PREFIX}/evidence", tags=["Evidence"])

# Claims extraction & verification endpoints (new)
app.include_router(claims.router, prefix=f"{PREFIX}/claims", tags=["Claims"])

# Legacy analysis endpoints (still functional)
app.include_router(analyze.router, prefix=PREFIX, tags=["Analysis"])
app.include_router(status.router, prefix=PREFIX, tags=["Status"])
app.include_router(results.router, prefix=PREFIX, tags=["Results"])

