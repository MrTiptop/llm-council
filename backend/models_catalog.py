# MrTiptop
"""Curated model catalog with domain/genre focus for council selection.

OpenRouter IDs are real where possible. Focus scores are editorial judgments
used to rank models for a topic (law, video, code, etc.) — not vendor claims.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

# Default council size when auto-selecting from a genre search
DEFAULT_COUNCIL_SIZE = 4

# Genre aliases → canonical tags
GENRE_ALIASES = {
    "law": "legal",
    "lawyer": "legal",
    "legal": "legal",
    "legislation": "legal",
    "contract": "legal",
    "video": "video",
    "video generation": "video",
    "videogen": "video",
    "film": "video",
    "animation": "video",
    "image": "image",
    "images": "image",
    "vision": "image",
    "photo": "image",
    "design": "image",
    "code": "code",
    "coding": "code",
    "programming": "code",
    "software": "code",
    "dev": "code",
    "medical": "medical",
    "medicine": "medical",
    "health": "medical",
    "clinical": "medical",
    "math": "math",
    "mathematics": "math",
    "reasoning": "reasoning",
    "logic": "reasoning",
    "science": "science",
    "research": "science",
    "writing": "writing",
    "creative": "writing",
    "story": "writing",
    "finance": "finance",
    "financial": "finance",
    "trading": "finance",
    "business": "business",
    "general": "general",
    "chat": "general",
    "fast": "fast",
    "cheap": "fast",
}


MODEL_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "openai/gpt-5.1",
        "name": "GPT-5.1",
        "provider": "openai",
        "summary": "Strong general reasoning, writing, and professional analysis.",
        "focus": {
            "general": 9, "reasoning": 9, "writing": 8, "code": 8,
            "legal": 8, "business": 8, "science": 7, "medical": 6, "math": 8,
        },
    },
    {
        "id": "openai/o3",
        "name": "o3",
        "provider": "openai",
        "summary": "Deep reasoning model; strong on hard analysis and STEM.",
        "focus": {
            "reasoning": 10, "math": 10, "science": 9, "code": 9,
            "legal": 7, "general": 7, "medical": 7,
        },
    },
    {
        "id": "openai/gpt-4o",
        "name": "GPT-4o",
        "provider": "openai",
        "summary": "Multimodal generalist with solid vision and everyday tasks.",
        "focus": {
            "general": 8, "image": 8, "writing": 7, "code": 7,
            "business": 7, "legal": 6,
        },
    },
    {
        "id": "google/gemini-3-pro-preview",
        "name": "Gemini 3 Pro",
        "provider": "google",
        "summary": "Long-context synthesis; strong research and multimodal work.",
        "focus": {
            "general": 9, "science": 9, "reasoning": 8, "writing": 8,
            "image": 8, "video": 7, "legal": 7, "code": 8, "medical": 7,
        },
    },
    {
        "id": "google/gemini-2.5-pro",
        "name": "Gemini 2.5 Pro",
        "provider": "google",
        "summary": "Reliable long-context model for research and analysis.",
        "focus": {
            "general": 8, "science": 8, "reasoning": 8, "writing": 7,
            "code": 7, "legal": 7, "image": 7,
        },
    },
    {
        "id": "google/gemini-2.5-flash",
        "name": "Gemini 2.5 Flash",
        "provider": "google",
        "summary": "Fast, inexpensive generalist for quick drafts.",
        "focus": {"fast": 10, "general": 7, "writing": 6, "code": 6},
    },
    {
        "id": "anthropic/claude-sonnet-4.5",
        "name": "Claude Sonnet 4.5",
        "provider": "anthropic",
        "summary": "Careful analysis and writing; strong on policy and legal tone.",
        "focus": {
            "legal": 9, "writing": 9, "reasoning": 9, "general": 9,
            "code": 8, "business": 8, "science": 8, "medical": 7,
        },
    },
    {
        "id": "anthropic/claude-opus-4.6",
        "name": "Claude Opus 4.6",
        "provider": "anthropic",
        "summary": "Top-tier deliberation for complex professional domains.",
        "focus": {
            "legal": 10, "reasoning": 10, "writing": 9, "science": 9,
            "medical": 8, "code": 8, "business": 9, "general": 9,
        },
    },
    {
        "id": "anthropic/claude-opus-4",
        "name": "Claude Opus 4",
        "provider": "anthropic",
        "summary": "Deep reasoning with strong professional and legal analysis.",
        "focus": {
            "legal": 9, "reasoning": 9, "writing": 9, "science": 8,
            "medical": 8, "code": 8, "general": 8,
        },
    },
    {
        "id": "x-ai/grok-4",
        "name": "Grok 4",
        "provider": "x-ai",
        "summary": "Broad generalist with timely knowledge and conversational style.",
        "focus": {
            "general": 8, "reasoning": 8, "writing": 7, "code": 7,
            "business": 7, "legal": 6,
        },
    },
    {
        "id": "deepseek/deepseek-r1",
        "name": "DeepSeek R1",
        "provider": "deepseek",
        "summary": "Reasoning-first model; excellent math and code.",
        "focus": {
            "reasoning": 10, "math": 10, "code": 9, "science": 8, "general": 7,
        },
    },
    {
        "id": "deepseek/deepseek-chat",
        "name": "DeepSeek Chat",
        "provider": "deepseek",
        "summary": "Capable general chat and coding at low cost.",
        "focus": {"code": 8, "general": 7, "fast": 8, "math": 7},
    },
    {
        "id": "meta-llama/llama-4-maverick",
        "name": "Llama 4 Maverick",
        "provider": "meta-llama",
        "summary": "Open-weight generalist with solid multimodal chops.",
        "focus": {
            "general": 8, "image": 7, "code": 7, "writing": 7, "fast": 7,
        },
    },
    {
        "id": "mistralai/mistral-large",
        "name": "Mistral Large",
        "provider": "mistralai",
        "summary": "Strong European generalist; solid multilingual and business use.",
        "focus": {
            "general": 8, "business": 8, "writing": 7, "code": 7, "legal": 7,
        },
    },
    {
        "id": "mistralai/codestral",
        "name": "Codestral",
        "provider": "mistralai",
        "summary": "Code-specialized model for software engineering tasks.",
        "focus": {"code": 9, "math": 6, "general": 5, "fast": 7},
    },
    {
        "id": "cohere/command-r-plus",
        "name": "Command R+",
        "provider": "cohere",
        "summary": "Enterprise RAG-oriented model; strong for grounded business answers.",
        "focus": {
            "business": 9, "general": 7, "writing": 7, "legal": 6, "finance": 7,
        },
    },
    {
        "id": "perplexity/sonar-pro",
        "name": "Sonar Pro",
        "provider": "perplexity",
        "summary": "Search-grounded answers; useful for current events and research.",
        "focus": {
            "science": 8, "general": 8, "business": 7, "finance": 7, "legal": 6,
        },
    },
    {
        "id": "qwen/qwen3-235b-a22b",
        "name": "Qwen3 235B",
        "provider": "qwen",
        "summary": "Large multilingual model with strong STEM and coding.",
        "focus": {
            "code": 9, "math": 9, "science": 8, "reasoning": 8, "general": 8,
        },
    },
    {
        "id": "qwen/qwen-2.5-coder-32b-instruct",
        "name": "Qwen2.5 Coder 32B",
        "provider": "qwen",
        "summary": "Coding specialist for implementation and debugging.",
        "focus": {"code": 10, "math": 7, "fast": 7, "general": 5},
    },
    {
        "id": "google/gemini-2.0-flash-exp:free",
        "name": "Gemini 2.0 Flash Exp",
        "provider": "google",
        "summary": "Experimental multimodal flash model; image/video-aware prompts.",
        "focus": {"image": 8, "video": 8, "fast": 9, "general": 6},
    },
    {
        "id": "openai/gpt-4o-mini",
        "name": "GPT-4o Mini",
        "provider": "openai",
        "summary": "Small fast generalist for lightweight council seats.",
        "focus": {"fast": 9, "general": 7, "code": 6, "writing": 6},
    },
    {
        "id": "anthropic/claude-3.5-haiku",
        "name": "Claude 3.5 Haiku",
        "provider": "anthropic",
        "summary": "Fast Anthropic model for snappy drafting and triage.",
        "focus": {"fast": 9, "writing": 7, "general": 7, "legal": 5},
    },
    {
        "id": "x-ai/grok-3",
        "name": "Grok 3",
        "provider": "x-ai",
        "summary": "Prior Grok generation; capable general chat.",
        "focus": {"general": 7, "reasoning": 7, "code": 6, "writing": 6},
    },
    {
        "id": "nvidia/llama-3.1-nemotron-70b-instruct",
        "name": "Nemotron 70B",
        "provider": "nvidia",
        "summary": "Instruction-tuned Llama variant; solid STEM helper.",
        "focus": {"science": 8, "code": 8, "math": 8, "general": 7},
    },
    {
        "id": "microsoft/phi-4",
        "name": "Phi-4",
        "provider": "microsoft",
        "summary": "Compact reasoning model; efficient math and logic.",
        "focus": {"math": 8, "reasoning": 8, "fast": 8, "code": 7, "general": 6},
    },
]


def list_genres() -> List[Dict[str, Any]]:
    """Return available genres with model counts."""
    counts: Dict[str, int] = {}
    for model in MODEL_CATALOG:
        for tag in model.get("focus", {}):
            counts[tag] = counts.get(tag, 0) + 1

    genres = []
    for tag, count in sorted(counts.items()):
        genres.append({
            "id": tag,
            "label": tag.replace("-", " ").title(),
            "model_count": count,
        })
    return genres


def normalize_query(query: str) -> str:
    q = (query or "").strip().lower()
    if not q:
        return ""
    if q in GENRE_ALIASES:
        return GENRE_ALIASES[q]
    # Try multi-word aliases already in map; else first token alias
    if q in GENRE_ALIASES:
        return GENRE_ALIASES[q]
    parts = q.replace("/", " ").replace(",", " ").split()
    if parts and parts[0] in GENRE_ALIASES:
        return GENRE_ALIASES[parts[0]]
    return q


def _score_model(model: Dict[str, Any], query: str, genre: str) -> Tuple[float, str]:
    """Return (score, match_reason) for ranking a model against a query."""
    focus = model.get("focus", {})
    name = model.get("name", "").lower()
    mid = model.get("id", "").lower()
    summary = model.get("summary", "").lower()
    q = query.lower().strip()

    score = 0.0
    reason = ""

    if genre and genre in focus:
        score = float(focus[genre]) * 10.0
        reason = f"Rated {focus[genre]}/10 for {genre}"
    elif q and q in focus:
        score = float(focus[q]) * 10.0
        reason = f"Rated {focus[q]}/10 for {q}"

    # Text match boosts
    hay = f"{name} {mid} {summary} {' '.join(focus.keys())}"
    if q and q in hay:
        score += 15.0
        if not reason:
            reason = "Matched name or description"

    # Partial token matches
    for token in q.split():
        if len(token) < 3:
            continue
        if token in hay:
            score += 4.0

    if not reason and score > 0:
        reason = "Partial match"

    return score, reason


def search_models(
    query: str,
    limit: int = 20,
) -> Dict[str, Any]:
    """
    Search the catalog by genre/topic and return ranked matches plus
    an auto-selected council recommendation.
    """
    raw = (query or "").strip()
    genre = normalize_query(raw) if raw else ""

    scored: List[Dict[str, Any]] = []
    for model in MODEL_CATALOG:
        score, reason = _score_model(model, raw, genre)
        if raw and score <= 0:
            continue
        entry = {
            **model,
            "match_score": round(score, 2),
            "match_reason": reason or ("Catalog entry" if not raw else ""),
            "domain_score": model.get("focus", {}).get(genre) if genre else None,
        }
        scored.append(entry)

    # If no query, return full catalog sorted by general focus
    if not raw:
        scored = [
            {
                **m,
                "match_score": float(m.get("focus", {}).get("general", 5)) * 10,
                "match_reason": "General catalog",
                "domain_score": m.get("focus", {}).get("general"),
            }
            for m in MODEL_CATALOG
        ]

    scored.sort(key=lambda m: (-m["match_score"], m["id"]))
    matches = scored[:limit]

    selection = recommend_council(matches, genre=genre or "general")
    return {
        "query": raw,
        "genre": genre or None,
        "genres": list_genres(),
        "matches": matches,
        "selection": selection,
    }


def recommend_council(
    ranked_models: List[Dict[str, Any]],
    genre: str = "general",
    size: int = DEFAULT_COUNCIL_SIZE,
) -> Dict[str, Any]:
    """Pick council members + chairman from ranked matches."""
    picked: List[Dict[str, Any]] = []
    seen = set()

    for model in ranked_models:
        mid = model["id"]
        if mid in seen:
            continue
        picked.append(model)
        seen.add(mid)
        if len(picked) >= size:
            break

    # Pad with strong generalists if the niche is thin
    if len(picked) < size:
        fillers = sorted(
            MODEL_CATALOG,
            key=lambda m: (
                -m.get("focus", {}).get("general", 0),
                -m.get("focus", {}).get("reasoning", 0),
            ),
        )
        for model in fillers:
            if model["id"] in seen:
                continue
            entry = {
                **model,
                "match_score": float(model.get("focus", {}).get("general", 5)) * 5,
                "match_reason": "Strong generalist (padding)",
                "domain_score": model.get("focus", {}).get(genre),
            }
            picked.append(entry)
            seen.add(model["id"])
            if len(picked) >= size:
                break

    if not picked:
        fallback = [m for m in MODEL_CATALOG if m["focus"].get("general", 0) >= 8]
        fallback.sort(key=lambda m: -m["focus"].get("general", 0))
        picked = fallback[:size]

    council = picked[:size]
    chairman = max(
        council,
        key=lambda m: (
            m.get("domain_score") or 0,
            m.get("match_score") or 0,
            m.get("focus", {}).get("reasoning", 0),
        ),
    )

    return {
        "genre": genre,
        "council_models": [m["id"] for m in council],
        "chairman_model": chairman["id"],
        "council": [
            {
                "id": m["id"],
                "name": m["name"],
                "match_reason": m.get("match_reason"),
                "domain_score": m.get("domain_score") or m.get("focus", {}).get(genre),
            }
            for m in council
        ],
        "chairman": {
            "id": chairman["id"],
            "name": chairman["name"],
            "match_reason": chairman.get("match_reason"),
        },
    }


def resolve_model_ids(model_ids: Optional[List[str]]) -> List[str]:
    """Validate model IDs; unknown IDs are still allowed (OpenRouter passthrough)."""
    if not model_ids:
        return []
    return [m.strip() for m in model_ids if m and m.strip()]
