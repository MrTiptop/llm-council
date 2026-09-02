# MrTiptop
"""FastAPI backend for LLM Council."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Tuple
import uuid
import json
import asyncio

from . import storage
from .config import COUNCIL_MODELS, CHAIRMAN_MODEL, OPENROUTER_API_KEY
from .openrouter import close_client
from .models_catalog import search_models, list_genres, resolve_model_ids
from .council import (
    run_full_council,
    generate_conversation_title,
    stage1_collect_responses,
    stage2_collect_rankings,
    stage3_synthesize_final,
    calculate_aggregate_rankings,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage shared resources for the app lifecycle."""
    yield
    await close_client()


app = FastAPI(title="LLM Council API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SendMessageRequest(BaseModel):
    """Request to send a message in a conversation."""
    content: str
    council_models: Optional[List[str]] = Field(
        default=None,
        description="Optional OpenRouter model IDs for this council run",
    )
    chairman_model: Optional[str] = Field(
        default=None,
        description="Optional chairman model ID for this run",
    )
    genre: Optional[str] = Field(
        default=None,
        description="Optional genre/topic label used to select models",
    )


class ConversationMetadata(BaseModel):
    id: str
    created_at: str
    title: str
    message_count: int


class Conversation(BaseModel):
    id: str
    created_at: str
    title: str
    messages: List[Dict[str, Any]]


def _resolve_roster(request: SendMessageRequest) -> Tuple[List[str], str, Optional[str]]:
    """Resolve council + chairman from request or genre search or defaults."""
    genre = request.genre
    models = resolve_model_ids(request.council_models)
    chairman = (request.chairman_model or "").strip() or None

    if not models and genre:
        result = search_models(genre)
        selection = result.get("selection") or {}
        models = selection.get("council_models") or []
        chairman = chairman or selection.get("chairman_model")

    if not models:
        models = list(COUNCIL_MODELS)
    if not chairman:
        chairman = CHAIRMAN_MODEL

    return models, chairman, genre


@app.get("/")
async def root():
    return {"status": "ok", "service": "LLM Council API"}


@app.get("/api/config")
async def get_config():
    return {
        "council_models": COUNCIL_MODELS,
        "chairman_model": CHAIRMAN_MODEL,
        "api_key_configured": bool(OPENROUTER_API_KEY),
        "genres": list_genres(),
    }


@app.get("/api/models/search")
async def models_search(q: str = Query("", description="Genre or topic, e.g. law, video, code")):
    """Search catalog by genre/topic and return ranked matches + auto selection."""
    return search_models(q)


@app.get("/api/models/genres")
async def models_genres():
    return {"genres": list_genres()}


@app.get("/api/conversations", response_model=List[ConversationMetadata])
async def list_conversations():
    return storage.list_conversations()


@app.post("/api/conversations", response_model=Conversation)
async def create_conversation():
    conversation_id = str(uuid.uuid4())
    return storage.create_conversation(conversation_id)


@app.get("/api/conversations/{conversation_id}", response_model=Conversation)
async def get_conversation(conversation_id: str):
    conversation = storage.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@app.delete("/api/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    deleted = storage.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "deleted", "id": conversation_id}


@app.post("/api/conversations/{conversation_id}/message")
async def send_message(conversation_id: str, request: SendMessageRequest):
    conversation = storage.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    is_first_message = len(conversation["messages"]) == 0
    storage.add_user_message(conversation_id, request.content)

    if is_first_message:
        title = await generate_conversation_title(request.content)
        storage.update_conversation_title(conversation_id, title)

    models, chairman, genre = _resolve_roster(request)
    stage1_results, stage2_results, stage3_result, metadata = await run_full_council(
        request.content,
        models=models,
        chairman=chairman,
    )
    metadata = {
        **metadata,
        "genre": genre,
    }

    storage.add_assistant_message(
        conversation_id,
        stage1_results,
        stage2_results,
        stage3_result,
        metadata,
    )

    return {
        "stage1": stage1_results,
        "stage2": stage2_results,
        "stage3": stage3_result,
        "metadata": metadata,
    }


@app.post("/api/conversations/{conversation_id}/message/stream")
async def send_message_stream(conversation_id: str, request: SendMessageRequest):
    conversation = storage.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    is_first_message = len(conversation["messages"]) == 0
    models, chairman, genre = _resolve_roster(request)

    async def event_generator():
        try:
            storage.add_user_message(conversation_id, request.content)

            title_task = None
            if is_first_message:
                title_task = asyncio.create_task(
                    generate_conversation_title(request.content)
                )

            yield f"data: {json.dumps({'type': 'roster', 'data': {'council_models': models, 'chairman_model': chairman, 'genre': genre}})}\n\n"

            yield f"data: {json.dumps({'type': 'stage1_start'})}\n\n"
            stage1_results = await stage1_collect_responses(request.content, models)

            if not stage1_results:
                error_result = {
                    "model": "error",
                    "response": "All models failed to respond. Please try again.",
                }
                metadata: Dict[str, Any] = {
                    "council_models": models,
                    "chairman_model": chairman,
                    "genre": genre,
                }
                storage.add_assistant_message(
                    conversation_id, [], [], error_result, metadata
                )
                yield f"data: {json.dumps({'type': 'error', 'message': error_result['response']})}\n\n"
                return

            yield f"data: {json.dumps({'type': 'stage1_complete', 'data': stage1_results})}\n\n"

            yield f"data: {json.dumps({'type': 'stage2_start'})}\n\n"
            stage2_results, label_to_model = await stage2_collect_rankings(
                request.content, stage1_results, models
            )
            aggregate_rankings = calculate_aggregate_rankings(
                stage2_results, label_to_model
            )
            metadata = {
                "label_to_model": label_to_model,
                "aggregate_rankings": aggregate_rankings,
                "council_models": models,
                "chairman_model": chairman,
                "genre": genre,
            }
            yield f"data: {json.dumps({'type': 'stage2_complete', 'data': stage2_results, 'metadata': metadata})}\n\n"

            yield f"data: {json.dumps({'type': 'stage3_start'})}\n\n"
            stage3_result = await stage3_synthesize_final(
                request.content, stage1_results, stage2_results, chairman
            )
            yield f"data: {json.dumps({'type': 'stage3_complete', 'data': stage3_result})}\n\n"

            if title_task:
                title = await title_task
                storage.update_conversation_title(conversation_id, title)
                yield f"data: {json.dumps({'type': 'title_complete', 'data': {'title': title}})}\n\n"

            storage.add_assistant_message(
                conversation_id,
                stage1_results,
                stage2_results,
                stage3_result,
                metadata,
            )

            yield f"data: {json.dumps({'type': 'complete'})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
