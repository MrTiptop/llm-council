"""OpenRouter API client for making LLM requests."""

import asyncio
import httpx
import logging
from typing import List, Dict, Any, Optional
from .config import OPENROUTER_API_KEY, OPENROUTER_API_URL

logger = logging.getLogger(__name__)

# Retry configuration
MAX_RETRIES = 3
INITIAL_RETRY_DELAY = 1.0  # seconds
MAX_RETRY_DELAY = 10.0  # seconds
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}  # Rate limit and server errors


async def query_model(
    model: str,
    messages: List[Dict[str, str]],
    timeout: float = 120.0,
    max_retries: int = MAX_RETRIES
) -> Optional[Dict[str, Any]]:
    """
    Query a single model via OpenRouter API with retry logic.

    Args:
        model: OpenRouter model identifier (e.g., "openai/gpt-4o")
        messages: List of message dicts with 'role' and 'content'
        timeout: Request timeout in seconds
        max_retries: Maximum number of retry attempts

    Returns:
        Response dict with 'content' and optional 'reasoning_details', or None if failed
    """
    # Validate API key
    if not OPENROUTER_API_KEY:
        logger.error("❌ OpenRouter API key is not configured. Please set OPENROUTER_API_KEY in .env or settings.")
        logger.error("   Get your API key from: https://openrouter.ai/keys")
        return None

    # Build headers according to OpenRouter API spec
    # https://openrouter.ai/docs
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        # Optional headers for app attribution (helps with OpenRouter leaderboards)
        "HTTP-Referer": "http://localhost:5178",  # Your app URL
        "X-Title": "D3LT4 AI - LLM Council",  # Your app name
    }

    payload = {
        "model": model,
        "messages": messages,
    }

    last_exception = None
    
    for attempt in range(max_retries + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    OPENROUTER_API_URL,
                    headers=headers,
                    json=payload
                )
                
                # Check if status code is retryable
                if response.status_code in RETRYABLE_STATUS_CODES and attempt < max_retries:
                    delay = min(INITIAL_RETRY_DELAY * (2 ** attempt), MAX_RETRY_DELAY)
                    logger.warning(
                        f"Retryable error {response.status_code} querying model {model} "
                        f"(attempt {attempt + 1}/{max_retries + 1}). Retrying in {delay}s..."
                    )
                    await asyncio.sleep(delay)
                    continue
                
                response.raise_for_status()

                # Log rate limit headers for diagnostics (helpful for free accounts)
                rate_limit_remaining = response.headers.get("x-ratelimit-remaining-requests")
                rate_limit_limit = response.headers.get("x-ratelimit-limit-requests")
                if rate_limit_remaining is not None:
                    logger.info(f"Rate limit: {rate_limit_remaining}/{rate_limit_limit} requests remaining")
                    if int(rate_limit_remaining) < 10:
                        logger.warning(f"⚠️ Low rate limit remaining: {rate_limit_remaining} requests left")

                data = response.json()
                
                # Handle different response formats
                if 'choices' not in data or len(data['choices']) == 0:
                    error_msg = f"Invalid response format from {model}: no choices in response"
                    logger.error(error_msg)
                    logger.debug(f"Response data: {data}")
                    return None
                
                message = data['choices'][0].get('message', {})
                
                if 'content' not in message:
                    error_msg = f"Invalid response format from {model}: no content in message"
                    logger.error(error_msg)
                    logger.debug(f"Message data: {message}")
                    return None

                return {
                    'content': message.get('content'),
                    'reasoning_details': message.get('reasoning_details')
                }

        except httpx.HTTPStatusError as e:
            last_exception = e
            # Non-retryable status codes or max retries reached
            if e.response.status_code not in RETRYABLE_STATUS_CODES or attempt >= max_retries:
                error_text = e.response.text
                try:
                    error_json = e.response.json()
                    error_text = error_json.get('error', {}).get('message', error_text) if isinstance(error_json, dict) else error_text
                except:
                    pass
                logger.error(f"HTTP error querying model {model}: {e.response.status_code} - {error_text}")
                
                # Special handling for specific error codes per OpenRouter API spec
                if e.response.status_code == 401:
                    logger.error(f"Unauthorized (401) for model {model}. Invalid or missing OpenRouter API key. Please check your API key in .env or settings.")
                elif e.response.status_code == 402:
                    logger.error(f"❌ Payment required (402) for model {model}.")
                    logger.error(f"   This model may require credits OR privacy settings not enabled.")
                    logger.error(f"   For FREE models to work:")
                    logger.error(f"   1. Go to https://openrouter.ai/settings/privacy")
                    logger.error(f"   2. Enable 'Enable free endpoints that may train on inputs'")
                    logger.error(f"   3. Enable 'Enable free endpoints that may publish prompts'")
                    logger.error(f"   4. Use models with :free suffix (e.g., google/gemini-2.0-flash-exp:free)")
                elif e.response.status_code == 404:
                    logger.error(f"❌ Model not found (404) for {model}.")
                    logger.error(f"   This model doesn't exist or is not available. Skipping fallback for this model.")
                elif e.response.status_code == 429:
                    rate_limit_reset = e.response.headers.get("x-ratelimit-reset-requests")
                    logger.error(f"❌ Rate limit exceeded (429) for model {model}.")
                    logger.error(f"   You've used all 50 free requests for today. Wait 24 hours or add credits.")
                    logger.error(f"   Check usage: https://openrouter.ai/activity")
                    if rate_limit_reset:
                        logger.error(f"   Rate limit resets at: {rate_limit_reset}")
                
                return None
            # Retryable error - continue to retry logic above
            delay = min(INITIAL_RETRY_DELAY * (2 ** attempt), MAX_RETRY_DELAY)
            logger.warning(
                f"HTTP error {e.response.status_code} querying model {model} "
                f"(attempt {attempt + 1}/{max_retries + 1}). Retrying in {delay}s..."
            )
            await asyncio.sleep(delay)
            
        except httpx.TimeoutException as e:
            last_exception = e
            if attempt >= max_retries:
                logger.error(f"Timeout querying model {model} after {max_retries + 1} attempts: {e}")
                return None
            delay = min(INITIAL_RETRY_DELAY * (2 ** attempt), MAX_RETRY_DELAY)
            logger.warning(
                f"Timeout querying model {model} (attempt {attempt + 1}/{max_retries + 1}). "
                f"Retrying in {delay}s..."
            )
            await asyncio.sleep(delay)
            
        except httpx.RequestError as e:
            last_exception = e
            if attempt >= max_retries:
                logger.error(f"Request error querying model {model} after {max_retries + 1} attempts: {e}")
                return None
            delay = min(INITIAL_RETRY_DELAY * (2 ** attempt), MAX_RETRY_DELAY)
            logger.warning(
                f"Request error querying model {model} (attempt {attempt + 1}/{max_retries + 1}). "
                f"Retrying in {delay}s..."
            )
            await asyncio.sleep(delay)
            
        except Exception as e:
            last_exception = e
            logger.error(f"Unexpected error querying model {model}: {e}", exc_info=True)
            return None
    
    # If we exhausted all retries
    if last_exception:
        logger.error(f"Failed to query model {model} after {max_retries + 1} attempts: {last_exception}")
    return None


async def query_models_parallel(
    models: List[str],
    messages: List[Dict[str, str]]
) -> Dict[str, Optional[Dict[str, Any]]]:
    """
    Query multiple models in parallel.

    Args:
        models: List of OpenRouter model identifiers
        messages: List of message dicts to send to each model

    Returns:
        Dict mapping model identifier to response dict (or None if failed)
    """
    # Create tasks for all models
    tasks = [query_model(model, messages) for model in models]

    # Wait for all to complete (return_exceptions=True to handle failures gracefully)
    responses = await asyncio.gather(*tasks, return_exceptions=True)

    # Map models to their responses, converting exceptions to None
    result = {}
    for model, response in zip(models, responses):
        if isinstance(response, Exception):
            logger.error(f"Exception in parallel query for {model}: {response}")
            result[model] = None
        else:
            result[model] = response
    
    return result
