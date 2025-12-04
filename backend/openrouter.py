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
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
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

                data = response.json()
                message = data['choices'][0]['message']

                return {
                    'content': message.get('content'),
                    'reasoning_details': message.get('reasoning_details')
                }

        except httpx.HTTPStatusError as e:
            last_exception = e
            # Non-retryable status codes or max retries reached
            if e.response.status_code not in RETRYABLE_STATUS_CODES or attempt >= max_retries:
                logger.error(f"HTTP error querying model {model}: {e.response.status_code} - {e.response.text}")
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
