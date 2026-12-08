"""Configuration helpers for the LangGraph + CrewAI FastAPI service."""

import os
from pathlib import Path

from crewai import LLM
from dotenv import load_dotenv

from shared.groq_config import get_groq_api_key, resolve_groq_model

load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
A2A_SERVER_URL = os.getenv("A2A_SERVER_URL", "http://a2a-specialist:8001").rstrip("/")
LOGS_DIR = Path(os.getenv("LOGS_DIR", "/app/logs"))
EVIDENCE_DIR = Path(os.getenv("EVIDENCE_DIR", "/app/evidence"))


def get_crewai_llm() -> LLM:
    """Build a CrewAI LLM instance configured for Groq via LiteLLM."""
    api_key = get_groq_api_key()
    raw_preferred = GROQ_MODEL.removeprefix("groq/")
    active_model = resolve_groq_model(raw_preferred, api_key)
    model_id = active_model if active_model.startswith("groq/") else f"groq/{active_model}"
    return LLM(model=model_id, api_key=api_key, temperature=0.0)
