"""FastAPI backend for LLM Council."""

import logging
import uuid
import json
import asyncio
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, field_validator
from typing import List, Dict, Any, Optional

from . import storage
from . import settings as settings_module
from .council import run_full_council, generate_conversation_title, stage1_collect_responses, stage2_collect_rankings, stage3_synthesize_final, calculate_aggregate_rankings
from .constants import MAX_MESSAGE_LENGTH, MIN_MESSAGE_LENGTH
from .config import CORS_ORIGINS
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="LLM Council API")

# Enable CORS - configurable via CORS_ORIGINS environment variable
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateConversationRequest(BaseModel):
    """Request to create a new conversation."""
    pass


class SendMessageRequest(BaseModel):
    """Request to send a message in a conversation."""
    content: str
    chairman_model: Optional[str] = None  # Optional chairman override
    
    @field_validator('content')
    @classmethod
    def validate_content(cls, v: str) -> str:
        """Validate message content."""
        if not v or not v.strip():
            raise ValueError("Message content cannot be empty")
        if len(v) > MAX_MESSAGE_LENGTH:
            raise ValueError(f"Message content too long (max {MAX_MESSAGE_LENGTH} characters)")
        if len(v.strip()) < MIN_MESSAGE_LENGTH:
            raise ValueError("Message content too short")
        return v


class ConversationMetadata(BaseModel):
    """Conversation metadata for list view."""
    id: str
    created_at: str
    title: str
    message_count: int


class Conversation(BaseModel):
    """Full conversation with all messages."""
    id: str
    created_at: str
    title: str
    messages: List[Dict[str, Any]]


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "LLM Council API"}


@app.get("/api/config")
async def get_config():
    """Get current configuration (models, chairman, etc.)."""
    settings = settings_module.load_settings()
    council_models = settings.get("council_models", [])
    chairman_model = settings.get("chairman_model", "")
    available_models = list(set(council_models + [chairman_model])) if chairman_model else council_models
    return {
        "council_models": council_models,
        "chairman_model": chairman_model,
        "available_models": available_models
    }


@app.get("/api/settings")
async def get_settings():
    """Get current settings."""
    settings = settings_module.load_settings()
    # Don't return the API key in the response
    safe_settings = {k: v for k, v in settings.items() if k != "openrouter_api_key"}
    safe_settings["api_key_configured"] = bool(settings.get("openrouter_api_key")) or bool(os.getenv("OPENROUTER_API_KEY"))
    
    # Fetch models dynamically from OpenRouter API
    try:
        safe_settings["available_models"] = await settings_module.fetch_models_from_openrouter()
    except Exception as e:
        logger.warning(f"Failed to fetch models from OpenRouter, using fallback: {e}")
        safe_settings["available_models"] = settings_module.get_fallback_models()
    
    return safe_settings


class UpdateSettingsRequest(BaseModel):
    """Request to update settings."""
    council_models: Optional[List[str]] = None
    chairman_model: Optional[str] = None
    openrouter_api_key: Optional[str] = None


@app.put("/api/settings")
async def update_settings(request: UpdateSettingsRequest):
    """Update settings."""
    current_settings = settings_module.load_settings()
    
    # Update settings
    if request.council_models is not None:
        current_settings["council_models"] = request.council_models
    if request.chairman_model is not None:
        current_settings["chairman_model"] = request.chairman_model
    if request.openrouter_api_key is not None:
        current_settings["openrouter_api_key"] = request.openrouter_api_key
        # Also update .env file
        settings_module.update_api_key_in_env(request.openrouter_api_key)
        # Update the config module's API key
        from .config import OPENROUTER_API_KEY
        os.environ["OPENROUTER_API_KEY"] = request.openrouter_api_key
    
    # Save settings
    if settings_module.save_settings(current_settings):
        return {"status": "success", "message": "Settings updated successfully"}
    else:
        raise HTTPException(status_code=500, detail="Failed to save settings")


@app.get("/api/conversations", response_model=List[ConversationMetadata])
async def list_conversations():
    """List all conversations (metadata only)."""
    return storage.list_conversations()


@app.post("/api/conversations", response_model=Conversation)
async def create_conversation(request: CreateConversationRequest):
    """Create a new conversation."""
    conversation_id = str(uuid.uuid4())
    conversation = storage.create_conversation(conversation_id)
    return conversation


@app.get("/api/conversations/{conversation_id}", response_model=Conversation)
async def get_conversation(conversation_id: str):
    """Get a specific conversation with all its messages."""
    conversation = storage.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@app.delete("/api/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation."""
    try:
        deleted = storage.delete_conversation(conversation_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return {"status": "deleted", "id": conversation_id}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting conversation {conversation_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to delete conversation")


@app.put("/api/conversations/{conversation_id}/messages/{message_index}")
async def update_message(conversation_id: str, message_index: int, request: SendMessageRequest):
    """Update a user message and remove subsequent assistant messages."""
    try:
        storage.update_user_message(conversation_id, message_index, request.content)
        conversation = storage.get_conversation(conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return conversation
    except IndexError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating message {message_index} in conversation {conversation_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to update message")


@app.post("/api/conversations/{conversation_id}/message")
async def send_message(conversation_id: str, request: SendMessageRequest):
    """
    Send a message and run the 3-stage council process.
    Returns the complete response with all stages.
    """
    # Check if conversation exists
    conversation = storage.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Check if this is the first message
    is_first_message = len(conversation["messages"]) == 0

    # Add user message
    storage.add_user_message(conversation_id, request.content)

    # If this is the first message, generate a title
    if is_first_message:
        title = await generate_conversation_title(request.content)
        storage.update_conversation_title(conversation_id, title)

    # Run the 3-stage council process with optional chairman override
    chairman = request.chairman_model or CHAIRMAN_MODEL
    stage1_results, stage2_results, stage3_result, metadata = await run_full_council(
        request.content,
        chairman_model=chairman
    )

    # Add assistant message with all stages
    storage.add_assistant_message(
        conversation_id,
        stage1_results,
        stage2_results,
        stage3_result
    )

    # Return the complete response with metadata
    return {
        "stage1": stage1_results,
        "stage2": stage2_results,
        "stage3": stage3_result,
        "metadata": metadata
    }


@app.post("/api/conversations/{conversation_id}/message/stream")
async def send_message_stream(conversation_id: str, request: SendMessageRequest):
    """
    Send a message and stream the 3-stage council process.
    Returns Server-Sent Events as each stage completes.
    """
    # Check if conversation exists
    conversation = storage.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Check if this is the first message
    is_first_message = len(conversation["messages"]) == 0

    async def event_generator():
        try:
            # Add user message
            storage.add_user_message(conversation_id, request.content)

            # Start title generation in parallel (don't await yet)
            title_task = None
            if is_first_message:
                title_task = asyncio.create_task(generate_conversation_title(request.content))

            # Stage 1: Collect responses
            yield f"data: {json.dumps({'type': 'stage1_start'})}\n\n"
            stage1_results = await stage1_collect_responses(request.content)
            yield f"data: {json.dumps({'type': 'stage1_complete', 'data': stage1_results})}\n\n"

            # Stage 2: Collect rankings
            yield f"data: {json.dumps({'type': 'stage2_start'})}\n\n"
            stage2_results, label_to_model = await stage2_collect_rankings(request.content, stage1_results)
            aggregate_rankings = calculate_aggregate_rankings(stage2_results, label_to_model)
            yield f"data: {json.dumps({'type': 'stage2_complete', 'data': stage2_results, 'metadata': {'label_to_model': label_to_model, 'aggregate_rankings': aggregate_rankings}})}\n\n"

            # Stage 3: Synthesize final answer
            chairman = request.chairman_model or CHAIRMAN_MODEL
            yield f"data: {json.dumps({'type': 'stage3_start'})}\n\n"
            stage3_result = await stage3_synthesize_final(request.content, stage1_results, stage2_results, chairman_model=chairman)
            yield f"data: {json.dumps({'type': 'stage3_complete', 'data': stage3_result})}\n\n"

            # Wait for title generation if it was started
            if title_task:
                title = await title_task
                storage.update_conversation_title(conversation_id, title)
                yield f"data: {json.dumps({'type': 'title_complete', 'data': {'title': title}})}\n\n"

            # Save complete assistant message
            storage.add_assistant_message(
                conversation_id,
                stage1_results,
                stage2_results,
                stage3_result
            )

            # Send completion event
            yield f"data: {json.dumps({'type': 'complete'})}\n\n"

        except Exception as e:
            # Log error and send error event
            logger.error(f"Error in stream for conversation {conversation_id}: {e}", exc_info=True)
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
