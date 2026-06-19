"""DZ.IT FastAPI backend."""
from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(Path(__file__).resolve().parent / ".env")


def _parse_origins(raw):
    if not raw:
        return ["http://localhost:5173", "http://127.0.0.1:5173"]
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    return parts or ["http://localhost:5173", "http://127.0.0.1:5173"]


ALLOWED_ORIGINS = _parse_origins(os.getenv("ALLOWED_ORIGINS"))
PORT = int(os.getenv("PORT", "8000"))

from routers import analytics, chatbot, jobs
from services import data_service


@asynccontextmanager
async def lifespan(_):
    data_service.warmup()
    yield


app = FastAPI(
    title="DZ.IT API",
    version="2.2.0",
    docs_url="/docs",
    redoc_url="/redoc",
    description="DZ.IT - Algerian IT jobs market API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(jobs.router, prefix="/api/jobs", tags=["jobs"])
app.include_router(analytics.router, prefix="/api", tags=["analytics"])
app.include_router(chatbot.router, prefix="/api/chat", tags=["chatbot"])


class DatasetStatus(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    file: Optional[str] = None
    size: int = 0
    mtime: float = 0.0


class RagIndexStatus(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    built: bool = False
    total_chunks: int = Field(default=0, alias="totalChunks")
    job_chunks: Optional[int] = Field(default=None, alias="jobChunks")
    fact_chunks: Optional[int] = Field(default=None, alias="factChunks")
    hint: Optional[str] = None


class LlmConfig(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    backend: str = "ollama"
    ollama_host: str = Field(default="http://localhost:11434", alias="ollamaHost")
    ollama_model: str = Field(default="qwen2.5:7b", alias="ollamaModel")
    embedding_model: str = Field(default="sentence-transformers/all-MiniLM-L6-v2", alias="embeddingModel")


class AggregatesStatus(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    count: int = 0
    files: dict[str, int] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    status: str
    version: str
    total_jobs: int = Field(alias="totalJobs")
    dataset: DatasetStatus
    rag_index: RagIndexStatus = Field(alias="ragIndex")
    aggregates: AggregatesStatus
    llm: LlmConfig


def _dataset_status():
    candidates = [
        ROOT / "data" / "final" / "algeria_it_jobs_enriched.json",
        ROOT / "data" / "final" / "algeria_it_jobs_merged.json",
        ROOT / "data" / "final" / "algeria_it_jobs_final.csv",
    ]
    for p in candidates:
        if p.exists():
            return DatasetStatus(file=p.name, size=p.stat().st_size, mtime=p.stat().st_mtime)
    return DatasetStatus()


def _rag_index_status():
    idx = ROOT / "backend" / "services" / "chatbot" / "index"
    manifest = idx / "manifest.json"
    if not manifest.exists():
        return RagIndexStatus(built=False, hint="Run: python -m backend.services.chatbot.index_builder")
    try:
        data = json.loads(manifest.read_text())
        return RagIndexStatus(
            built=True,
            total_chunks=int(data.get("totalChunks") or data.get("total_chunks") or 0),
            job_chunks=data.get("jobChunks") or data.get("job_chunks"),
            fact_chunks=data.get("factChunks") or data.get("fact_chunks"),
        )
    except Exception:
        return RagIndexStatus(built=True, hint="manifest unreadable")


def _aggregates_status():
    dash = ROOT / "data" / "final" / "dashboard"
    files = {p.stem: p.stat().st_size for p in dash.glob("*.json")} if dash.exists() else {}
    return AggregatesStatus(count=len(files), files=files)


def _llm_config():
    return LlmConfig(
        backend=os.getenv("LLM_BACKEND", "ollama"),
        ollama_host=os.getenv("OLLAMA_BASE_URL") or os.getenv("OLLAMA_HOST", "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"),
        embedding_model=os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
    )


@app.get(
    "/api/health",
    response_model=HealthResponse,
    response_model_by_alias=True,
    tags=["meta"],
    summary="Operational status: dataset, RAG index, aggregates, LLM backend.",
)
def health():
    return HealthResponse(
        status="ok",
        version=app.version,
        total_jobs=data_service.total_jobs(),
        dataset=_dataset_status(),
        rag_index=_rag_index_status(),
        aggregates=_aggregates_status(),
        llm=_llm_config(),
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=True)
