"""Settings management for LLM Council."""

import json
import os
import fcntl
import logging
import httpx
from typing import List, Dict, Any, Optional
from pathlib import Path
from .config import DATA_DIR, OPENROUTER_API_KEY

logger = logging.getLogger(__name__)

SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")

# Default settings - Using FREE models with :free suffix for guaranteed free access
# Max 4 council models for free account, including Google, OpenAI, and Anthropic/Claude
# IMPORTANT: For free models to work, enable privacy settings at https://openrouter.ai/settings/privacy:
#   - "Enable free endpoints that may train on inputs"
#   - "Enable free endpoints that may publish prompts"
DEFAULT_SETTINGS = {
    "council_models": [
        "amazon/nova-2-lite-v1:free",  # Verified working (tested successfully)
        "google/gemini-2.0-flash-exp:free",  # Verified working (tested successfully)
        "google/gemma-3n-e4b-it:free",  # Verified working (exists, may hit rate limits)
        "meta-llama/llama-3.2-3b-instruct:free",  # Verified working (exists, may hit rate limits)
    ],
    "chairman_model": "amazon/nova-2-lite-v1:free",  # Most reliable - verified working
    "openrouter_api_key": None,  # Will be loaded from .env if not set
}


def ensure_settings_dir():
    """Ensure the settings directory exists."""
    Path(DATA_DIR).mkdir(parents=True, exist_ok=True)


def load_settings() -> Dict[str, Any]:
    """
    Load settings from file, or return defaults if file doesn't exist.
    
    Returns:
        Settings dictionary
    """
    ensure_settings_dir()
    
    if not os.path.exists(SETTINGS_FILE):
        return DEFAULT_SETTINGS.copy()
    
    try:
        with open(SETTINGS_FILE, 'r') as f:
            try:
                fcntl.flock(f.fileno(), fcntl.LOCK_SH)  # Shared lock for reading
                settings = json.load(f)
                # Merge with defaults to ensure all keys exist
                merged = DEFAULT_SETTINGS.copy()
                merged.update(settings)
                return merged
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)  # Release lock
    except (json.JSONDecodeError, IOError, OSError) as e:
        logger.warning(f"Failed to load settings file: {e}. Using defaults.")
        return DEFAULT_SETTINGS.copy()


def save_settings(settings: Dict[str, Any]) -> bool:
    """
    Save settings to file.
    
    Args:
        settings: Settings dictionary to save
        
    Returns:
        True if successful, False otherwise
    """
    ensure_settings_dir()
    
    try:
        # Only save non-sensitive defaults
        settings_to_save = {
            "council_models": settings.get("council_models", DEFAULT_SETTINGS["council_models"]),
            "chairman_model": settings.get("chairman_model", DEFAULT_SETTINGS["chairman_model"]),
        }
        # Only save API key if it's being updated (not None)
        if "openrouter_api_key" in settings and settings["openrouter_api_key"]:
            settings_to_save["openrouter_api_key"] = settings["openrouter_api_key"]
        
        with open(SETTINGS_FILE, 'w') as f:
            try:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)  # Exclusive lock
                json.dump(settings_to_save, f, indent=2)
                return True
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)  # Release lock
    except (IOError, OSError) as e:
        logger.error(f"Failed to save settings: {e}")
        return False


def update_api_key_in_env(api_key: str) -> bool:
    """
    Update the API key in the .env file.
    
    Args:
        api_key: The new API key
        
    Returns:
        True if successful, False otherwise
    """
    env_file = ".env"
    try:
        # Read existing .env file
        env_vars = {}
        if os.path.exists(env_file):
            with open(env_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        env_vars[key.strip()] = value.strip()
        
        # Update the API key
        env_vars["OPENROUTER_API_KEY"] = api_key
        
        # Write back to .env file
        with open(env_file, 'w') as f:
            for key, value in env_vars.items():
                f.write(f"{key}={value}\n")
        
        # Also update environment variable for current process
        os.environ["OPENROUTER_API_KEY"] = api_key
        
        logger.info("API key updated in .env file")
        return True
    except (IOError, OSError) as e:
        logger.error(f"Failed to update .env file: {e}")
        return False


async def fetch_models_from_openrouter() -> List[Dict[str, Any]]:
    """
    Fetch all available models from OpenRouter API.
    
    Returns:
        List of model dictionaries with id, name, pricing, and other info
    """
    api_key = OPENROUTER_API_KEY or os.getenv("OPENROUTER_API_KEY")
    
    if not api_key:
        logger.warning("No OpenRouter API key configured, returning fallback model list")
        return get_fallback_models()
    
    try:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            # Optional headers for app attribution
            "HTTP-Referer": "http://localhost:5178",
            "X-Title": "D3LT4 AI - LLM Council",
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                "https://openrouter.ai/api/v1/models",
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                models = []
                
                # Parse OpenRouter models response
                for model_data in data.get("data", []):
                    model_id = model_data.get("id", "")
                    if not model_id:
                        continue
                    
                    # Determine if model is free:
                    # 1. Check if it has ":free" suffix (free tier variant)
                    # 2. Check if pricing is $0 for both prompt and completion
                    pricing = model_data.get("pricing", {})
                    prompt_price = pricing.get("prompt", "0")
                    completion_price = pricing.get("completion", "0")
                    
                    is_free = (
                        model_id.endswith(":free") or
                        (prompt_price == "0" and completion_price == "0")
                    )
                    
                    models.append({
                        "id": model_id,
                        "name": model_data.get("name", model_id.split("/")[-1]),
                        "description": model_data.get("description", ""),
                        "context_length": model_data.get("context_length", 0),
                        "pricing": "free" if is_free else "paid",
                        "architecture": model_data.get("architecture", {}),
                        "top_provider": model_data.get("top_provider", {}),
                    })
                
                # Sort: free models first, then by name
                models.sort(key=lambda x: (x["pricing"] == "paid", x["name"].lower()))
                
                logger.info(f"Fetched {len(models)} models from OpenRouter")
                return models
            else:
                logger.error(f"Failed to fetch models from OpenRouter: {response.status_code} - {response.text}")
                return get_fallback_models()
                
    except Exception as e:
        logger.error(f"Error fetching models from OpenRouter: {e}")
        return get_fallback_models()


def get_fallback_models() -> List[Dict[str, Any]]:
    """
    Get a fallback list of popular models if API fetch fails.
    
    Returns:
        List of model dictionaries
    """
    return [
        {"id": "openai/gpt-4o", "name": "GPT-4o", "context_length": 128000, "pricing": "paid", "description": ""},
        {"id": "openai/gpt-4o-mini", "name": "GPT-4o Mini", "context_length": 128000, "pricing": "paid", "description": ""},
        {"id": "google/gemini-2.0-flash-exp", "name": "Gemini 2.0 Flash (Experimental)", "context_length": 1000000, "pricing": "free", "description": ""},
        {"id": "google/gemini-pro-1.5", "name": "Gemini Pro 1.5", "context_length": 2000000, "pricing": "free", "description": ""},
        {"id": "anthropic/claude-3.5-sonnet", "name": "Claude 3.5 Sonnet", "context_length": 200000, "pricing": "paid", "description": ""},
        {"id": "anthropic/claude-3-haiku", "name": "Claude 3 Haiku", "context_length": 200000, "pricing": "free", "description": ""},
        {"id": "meta-llama/llama-3.1-70b-instruct:free", "name": "Llama 3.1 70B (Free)", "context_length": 131072, "pricing": "free", "description": ""},
        {"id": "meta-llama/llama-3.1-8b-instruct:free", "name": "Llama 3.1 8B (Free)", "context_length": 131072, "pricing": "free", "description": ""},
    ]


def get_all_available_models() -> List[Dict[str, Any]]:
    """
    Get a list of all available models.
    For async contexts, use fetch_models_from_openrouter() instead.
    
    Returns:
        Fallback list of models (use async version for dynamic fetching)
    """
    return get_fallback_models()

