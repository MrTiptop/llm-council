"""JSON-based storage for conversations."""

import json
import os
import re
import fcntl
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
from .config import DATA_DIR
from .constants import DEFAULT_CONVERSATION_TITLE

logger = logging.getLogger(__name__)


def ensure_data_dir():
    """Ensure the data directory exists."""
    Path(DATA_DIR).mkdir(parents=True, exist_ok=True)


def validate_conversation_id(conversation_id: str) -> bool:
    """
    Validate conversation ID to prevent path traversal attacks.
    
    Args:
        conversation_id: The conversation ID to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not conversation_id:
        return False
    
    # UUID format validation: should match UUID pattern (8-4-4-4-12 hex digits)
    # Also allow simple alphanumeric strings with hyphens and underscores
    uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    simple_pattern = r'^[a-zA-Z0-9_-]+$'
    
    # Check for path traversal attempts
    if '..' in conversation_id or '/' in conversation_id or '\\' in conversation_id:
        return False
    
    # Must match UUID format or simple alphanumeric pattern
    return bool(re.match(uuid_pattern, conversation_id) or re.match(simple_pattern, conversation_id))


def get_conversation_path(conversation_id: str) -> str:
    """
    Get the file path for a conversation.
    
    Args:
        conversation_id: Unique identifier for the conversation
        
    Returns:
        File path for the conversation
        
    Raises:
        ValueError: If conversation_id is invalid
    """
    if not validate_conversation_id(conversation_id):
        raise ValueError(f"Invalid conversation ID: {conversation_id}")
    
    return os.path.join(DATA_DIR, f"{conversation_id}.json")


def create_conversation(conversation_id: str) -> Dict[str, Any]:
    """
    Create a new conversation.

    Args:
        conversation_id: Unique identifier for the conversation

    Returns:
        New conversation dict
    """
    ensure_data_dir()

    conversation = {
        "id": conversation_id,
        "created_at": datetime.utcnow().isoformat(),
        "title": DEFAULT_CONVERSATION_TITLE,
        "messages": []
    }

    # Save to file with locking
    path = get_conversation_path(conversation_id)
    with open(path, 'w') as f:
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)  # Exclusive lock
            json.dump(conversation, f, indent=2)
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)  # Release lock

    return conversation


def get_conversation(conversation_id: str) -> Optional[Dict[str, Any]]:
    """
    Load a conversation from storage.

    Args:
        conversation_id: Unique identifier for the conversation

    Returns:
        Conversation dict or None if not found
        
    Raises:
        ValueError: If conversation_id is invalid
    """
    path = get_conversation_path(conversation_id)

    if not os.path.exists(path):
        return None

    try:
        with open(path, 'r') as f:
            try:
                fcntl.flock(f.fileno(), fcntl.LOCK_SH)  # Shared lock for reading
                return json.load(f)
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)  # Release lock
    except json.JSONDecodeError as e:
        # Log and return None for corrupted files
        logger.warning(f"Corrupted JSON file for conversation {conversation_id}: {e}")
        return None
    except (IOError, OSError) as e:
        logger.error(f"Failed to read conversation {conversation_id}: {e}")
        return None


def save_conversation(conversation: Dict[str, Any]):
    """
    Save a conversation to storage.

    Args:
        conversation: Conversation dict to save
        
    Raises:
        ValueError: If conversation ID is invalid
        KeyError: If conversation dict is missing required fields
    """
    ensure_data_dir()
    
    if 'id' not in conversation:
        raise KeyError("Conversation dict must contain 'id' field")

    path = get_conversation_path(conversation['id'])
    try:
        # Use file locking to prevent corruption from concurrent writes
        with open(path, 'w') as f:
            try:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)  # Exclusive lock
                json.dump(conversation, f, indent=2)
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)  # Release lock
    except (IOError, OSError) as e:
        logger.error(f"Failed to save conversation {conversation['id']}: {e}")
        raise IOError(f"Failed to save conversation: {e}")


def list_conversations() -> List[Dict[str, Any]]:
    """
    List all conversations (metadata only).

    Returns:
        List of conversation metadata dicts
    """
    ensure_data_dir()

    conversations = []
    for filename in os.listdir(DATA_DIR):
        if filename.endswith('.json'):
            # Validate filename (remove .json extension for validation)
            conversation_id = filename[:-5]
            if not validate_conversation_id(conversation_id):
                continue  # Skip invalid filenames
                
            path = os.path.join(DATA_DIR, filename)
            try:
                with open(path, 'r') as f:
                    data = json.load(f)
                    # Validate the ID in the file matches the filename
                    if data.get("id") == conversation_id:
                        # Return metadata only
                        conversations.append({
                            "id": data["id"],
                            "created_at": data["created_at"],
                            "title": data.get("title", DEFAULT_CONVERSATION_TITLE),
                            "message_count": len(data["messages"])
                        })
            except (json.JSONDecodeError, KeyError, IOError):
                # Skip corrupted files - will be handled by storage validation
                continue

    # Sort by creation time, newest first
    conversations.sort(key=lambda x: x["created_at"], reverse=True)

    return conversations


def add_user_message(conversation_id: str, content: str):
    """
    Add a user message to a conversation.

    Args:
        conversation_id: Conversation identifier
        content: User message content
    """
    conversation = get_conversation(conversation_id)
    if conversation is None:
        raise ValueError(f"Conversation {conversation_id} not found")

    conversation["messages"].append({
        "role": "user",
        "content": content
    })

    save_conversation(conversation)


def add_assistant_message(
    conversation_id: str,
    stage1: List[Dict[str, Any]],
    stage2: List[Dict[str, Any]],
    stage3: Dict[str, Any]
):
    """
    Add an assistant message with all 3 stages to a conversation.

    Args:
        conversation_id: Conversation identifier
        stage1: List of individual model responses
        stage2: List of model rankings
        stage3: Final synthesized response
    """
    conversation = get_conversation(conversation_id)
    if conversation is None:
        raise ValueError(f"Conversation {conversation_id} not found")

    conversation["messages"].append({
        "role": "assistant",
        "stage1": stage1,
        "stage2": stage2,
        "stage3": stage3
    })

    save_conversation(conversation)


def update_conversation_title(conversation_id: str, title: str):
    """
    Update the title of a conversation.

    Args:
        conversation_id: Conversation identifier
        title: New title for the conversation
    """
    conversation = get_conversation(conversation_id)
    if conversation is None:
        raise ValueError(f"Conversation {conversation_id} not found")

    conversation["title"] = title
    save_conversation(conversation)


def update_user_message(conversation_id: str, message_index: int, new_content: str):
    """
    Update a user message in a conversation.

    Args:
        conversation_id: Conversation identifier
        message_index: Index of the message to update (0-based)
        new_content: New content for the message
        
    Raises:
        ValueError: If conversation not found or invalid message index
        IndexError: If message_index is out of range
    """
    conversation = get_conversation(conversation_id)
    if conversation is None:
        raise ValueError(f"Conversation {conversation_id} not found")
    
    messages = conversation.get("messages", [])
    if message_index < 0 or message_index >= len(messages):
        raise IndexError(f"Message index {message_index} out of range (0-{len(messages)-1})")
    
    message = messages[message_index]
    if message.get("role") != "user":
        raise ValueError(f"Message at index {message_index} is not a user message")
    
    # Update the message content
    message["content"] = new_content
    
    # If there's an assistant message after this user message, remove it and all subsequent messages
    # (since they were generated based on the old prompt)
    if message_index + 1 < len(messages):
        conversation["messages"] = messages[:message_index + 1]
    
    save_conversation(conversation)


def delete_conversation(conversation_id: str) -> bool:
    """
    Delete a conversation from storage.

    Args:
        conversation_id: Conversation identifier

    Returns:
        True if deleted, False if not found
        
    Raises:
        ValueError: If conversation_id is invalid
    """
    path = get_conversation_path(conversation_id)
    
    if not os.path.exists(path):
        return False
    
    try:
        os.remove(path)
        logger.info(f"Deleted conversation {conversation_id}")
        return True
    except (IOError, OSError) as e:
        logger.error(f"Failed to delete conversation {conversation_id}: {e}")
        raise IOError(f"Failed to delete conversation: {e}")
