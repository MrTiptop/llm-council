"""OpenRouter model catalog search."""

import time
from typing import Any, Dict, List, Optional

import httpx

from .config import OPENROUTER_API_KEY

OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"

# In-memory cache so we don't hammer OpenRouter on every keystroke
_cache: Dict[str, Any] = {"fetched_at": 0.0, "models": []}
_CACHE_TTL_SECONDS = 60 * 30  # 30 minutes


def _normalize_modalities(architecture: Optional[Dict[str, Any]]) -> List[str]:
    if not architecture:
        return []
    modality = architecture.get("modality") or architecture.get("input_modalities") or ""
    if isinstance(modality, list):
        return [str(m).lower() for m in modality]
    if isinstance(modality, str) and modality:
        # e.g. "text+image->text"
        parts = modality.replace("->", "+").replace(",", "+").split("+")
        return [p.strip().lower() for p in parts if p.strip()]
    return []


def _serialize_model(raw: Dict[str, Any]) -> Dict[str, Any]:
    architecture = raw.get("architecture") or {}
    modalities = _normalize_modalities(architecture)
    pricing = raw.get("pricing") or {}
    return {
        "id": raw.get("id", ""),
        "name": raw.get("name") or raw.get("id", ""),
        "description": (raw.get("description") or "")[:400],
        "context_length": raw.get("context_length"),
        "modalities": modalities,
        "supports_chat": "text" in modalities or not modalities,
        "pricing": {
            "prompt": pricing.get("prompt"),
            "completion": pricing.get("completion"),
        },
    }


async def fetch_openrouter_models(force: bool = False) -> List[Dict[str, Any]]:
    """Fetch and cache the OpenRouter model catalog."""
    now = time.time()
    if (
        not force
        and _cache["models"]
        and now - _cache["fetched_at"] < _CACHE_TTL_SECONDS
    ):
        return _cache["models"]

    headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}"}
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(OPENROUTER_MODELS_URL, headers=headers)
        response.raise_for_status()
        data = response.json()

    models = [_serialize_model(item) for item in data.get("data", [])]
    models = [m for m in models if m["id"]]
    _cache["models"] = models
    _cache["fetched_at"] = now
    return models


def _score_model(model: Dict[str, Any], query: str) -> int:
    """Higher score = better match for the search query."""
    q = query.lower().strip()
    if not q:
        return 0

    model_id = model["id"].lower()
    name = model["name"].lower()
    description = model["description"].lower()
    modalities = model.get("modalities") or []

    score = 0

    # Exact / strong modality hits (e.g. query "video")
    if q in modalities:
        score += 100
    if any(q in m for m in modalities):
        score += 60

    if q == model_id or q in model_id.split("/"):
        score += 90
    if model_id.startswith(q) or f"/{q}" in model_id:
        score += 50
    if q in model_id:
        score += 35

    if q in name:
        score += 40
    if q in description:
        score += 20

    # Prefer chat-capable models for council deliberation
    if model.get("supports_chat"):
        score += 5

    return score


async def search_models(
    query: str,
    limit: int = 24,
    chat_only: bool = True,
) -> List[Dict[str, Any]]:
    """
    Search OpenRouter models by topic / keyword.

    Matches against id, name, description, and modalities
    (e.g. "video", "code", "vision").
    """
    models = await fetch_openrouter_models()
    query = (query or "").strip()

    if chat_only:
        candidates = [m for m in models if m.get("supports_chat", True)]
    else:
        candidates = models

    if not query:
        # No query: return a useful default slice (popular-ish by context)
        ranked = sorted(
            candidates,
            key=lambda m: (m.get("context_length") or 0),
            reverse=True,
        )
        return ranked[:limit]

    scored = []
    for model in candidates:
        score = _score_model(model, query)
        if score > 0:
            scored.append((score, model))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [model for _, model in scored[:limit]]
