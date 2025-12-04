"""Configuration for the LLM Council."""

import os
from dotenv import load_dotenv

load_dotenv()

# Import settings module (avoid circular import)
try:
    from . import settings as settings_module
    _settings = settings_module.load_settings()
    
    # OpenRouter API key - check settings first, then .env
    OPENROUTER_API_KEY = _settings.get("openrouter_api_key") or os.getenv("OPENROUTER_API_KEY")
    
    # Council members - from settings, fallback to defaults (TESTED AND VERIFIED WORKING)
    COUNCIL_MODELS = _settings.get("council_models", [
        "amazon/nova-2-lite-v1:free",  # TESTED - works!
        "google/gemini-2.0-flash-exp:free",  # TESTED - works!
        "google/gemma-3n-e4b-it:free",  # Verified exists
        "meta-llama/llama-3.2-3b-instruct:free",  # Verified exists
    ])
    
    # Chairman model - from settings, fallback to default (MOST RELIABLE)
    CHAIRMAN_MODEL = _settings.get("chairman_model", "amazon/nova-2-lite-v1:free")
except Exception:
    # Fallback if settings module not available - using TESTED working models
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    COUNCIL_MODELS = [
        "amazon/nova-2-lite-v1:free",  # TESTED - works!
        "google/gemini-2.0-flash-exp:free",  # TESTED - works!
        "google/gemma-3n-e4b-it:free",
    ]
    CHAIRMAN_MODEL = "amazon/nova-2-lite-v1:free"

# OpenRouter API endpoint
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

# Data directory for conversation storage
DATA_DIR = "data/conversations"

# CORS origins - comma-separated list or "*" for all
# Default: localhost:5178 and localhost:3000 for development
CORS_ORIGINS_ENV = os.getenv("CORS_ORIGINS", "http://localhost:5178,http://localhost:3000")
if CORS_ORIGINS_ENV == "*":
    CORS_ORIGINS = ["*"]
else:
    CORS_ORIGINS = [origin.strip() for origin in CORS_ORIGINS_ENV.split(",") if origin.strip()]
