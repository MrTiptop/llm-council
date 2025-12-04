"""3-stage LLM Council orchestration."""

import re
import logging
from typing import List, Dict, Any, Tuple, Optional
from .openrouter import query_models_parallel, query_model
from .config import COUNCIL_MODELS, CHAIRMAN_MODEL
import logging
from .constants import (
    FINAL_RANKING_HEADER,
    RESPONSE_LABEL_PATTERN,
    NUMBERED_RANKING_PATTERN,
    ERROR_ALL_MODELS_FAILED,
    ERROR_CHAIRMAN_FAILED,
    DEFAULT_CONVERSATION_TITLE,
    TITLE_GENERATION_MODEL,
    TITLE_GENERATION_TIMEOUT,
    MAX_TITLE_LENGTH,
)

logger = logging.getLogger(__name__)


async def stage1_collect_responses(user_query: str) -> List[Dict[str, Any]]:
    """
    Stage 1: Collect individual responses from all council models.

    Args:
        user_query: The user's question

    Returns:
        List of dicts with 'model' and 'response' keys
    """
    messages = [{"role": "user", "content": user_query}]

    # Query all models in parallel
    responses = await query_models_parallel(COUNCIL_MODELS, messages)

    # Format results
    stage1_results = []
    for model, response in responses.items():
        if response is not None:  # Only include successful responses
            stage1_results.append({
                "model": model,
                "response": response.get('content', '')
            })

    return stage1_results


async def stage2_collect_rankings(
    user_query: str,
    stage1_results: List[Dict[str, Any]]
) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """
    Stage 2: Each model ranks the anonymized responses.

    Args:
        user_query: The original user query
        stage1_results: Results from Stage 1

    Returns:
        Tuple of (rankings list, label_to_model mapping)
    """
    # Create anonymized labels for responses (Response A, Response B, etc.)
    labels = [chr(65 + i) for i in range(len(stage1_results))]  # A, B, C, ...

    # Create mapping from label to model name
    label_to_model = {
        f"Response {label}": result['model']
        for label, result in zip(labels, stage1_results)
    }

    # Build the ranking prompt
    responses_text = "\n\n".join([
        f"Response {label}:\n{result['response']}"
        for label, result in zip(labels, stage1_results)
    ])

    ranking_prompt = f"""You are evaluating different responses to the following question:

Question: {user_query}

Here are the responses from different models (anonymized):

{responses_text}

Your task:
1. First, evaluate each response individually. For each response, explain what it does well and what it does poorly.
2. Then, at the very end of your response, provide a final ranking.

IMPORTANT: Your final ranking MUST be formatted EXACTLY as follows:
- Start with the line "{FINAL_RANKING_HEADER}" (all caps, with colon)
- Then list the responses from best to worst as a numbered list
- Each line should be: number, period, space, then ONLY the response label (e.g., "1. Response A")
- Do not add any other text or explanations in the ranking section

Example of the correct format for your ENTIRE response:

Response A provides good detail on X but misses Y...
Response B is accurate but lacks depth on Z...
Response C offers the most comprehensive answer...

{FINAL_RANKING_HEADER}
1. Response C
2. Response A
3. Response B

Now provide your evaluation and ranking:"""

    messages = [{"role": "user", "content": ranking_prompt}]

    # Get rankings from all council models in parallel
    responses = await query_models_parallel(COUNCIL_MODELS, messages)

    # Format results
    stage2_results = []
    for model, response in responses.items():
        if response is not None:
            full_text = response.get('content', '')
            parsed = parse_ranking_from_text(full_text)
            stage2_results.append({
                "model": model,
                "ranking": full_text,
                "parsed_ranking": parsed
            })

    return stage2_results, label_to_model


async def stage3_synthesize_final(
    user_query: str,
    stage1_results: List[Dict[str, Any]],
    stage2_results: List[Dict[str, Any]],
    chairman_model: Optional[str] = None
) -> Dict[str, Any]:
    """
    Stage 3: Chairman synthesizes final response.

    Args:
        user_query: The original user query
        stage1_results: Individual model responses from Stage 1
        stage2_results: Rankings from Stage 2
        chairman_model: Optional chairman model override (defaults to CHAIRMAN_MODEL)

    Returns:
        Dict with 'model' and 'response' keys
    """
    # Use provided chairman model or fall back to default
    selected_chairman = chairman_model or CHAIRMAN_MODEL
    
    # Check if we have valid stage1 and stage2 results
    if not stage1_results:
        logger.error("Stage 3 failed: No stage1 results available")
        return {
            "model": selected_chairman,
            "response": ERROR_CHAIRMAN_FAILED
        }
    
    if not stage2_results:
        logger.warning("Stage 3: No stage2 rankings available, proceeding with stage1 results only")
        # Build simplified context if no rankings available
        stage1_text = "\n\n".join([
            f"Model: {result['model']}\nResponse: {result['response']}"
            for result in stage1_results
        ])
        
        chairman_prompt = f"""You are the Chairman of an LLM Council. Multiple AI models have provided responses to a user's question.

Original Question: {user_query}

Individual Responses from Council Members:
{stage1_text}

Your task as Chairman is to synthesize all of this information into a single, comprehensive, accurate answer to the user's original question.

Provide a clear, well-reasoned final answer that represents the council's collective wisdom:"""
    else:
        # Build comprehensive context for chairman
        stage1_text = "\n\n".join([
            f"Model: {result['model']}\nResponse: {result['response']}"
            for result in stage1_results
        ])

        stage2_text = "\n\n".join([
            f"Model: {result['model']}\nRanking: {result['ranking']}"
            for result in stage2_results
        ])

        chairman_prompt = f"""You are the Chairman of an LLM Council. Multiple AI models have provided responses to a user's question, and then ranked each other's responses.

Original Question: {user_query}

STAGE 1 - Individual Responses:
{stage1_text}

STAGE 2 - Peer Rankings:
{stage2_text}

Your task as Chairman is to synthesize all of this information into a single, comprehensive, accurate answer to the user's original question. Consider:
- The individual responses and their insights
- The peer rankings and what they reveal about response quality
- Any patterns of agreement or disagreement

Provide a clear, well-reasoned final answer that represents the council's collective wisdom:"""

    messages = [{"role": "user", "content": chairman_prompt}]
    
    # Log prompt length for debugging
    prompt_length = len(chairman_prompt)
    logger.info(f"Stage 3: Querying chairman model {selected_chairman} with prompt length {prompt_length} chars")
    
    # Log stage1 and stage2 summary
    logger.info(f"Stage 3: Input - Stage1: {len(stage1_results)} results, Stage2: {len(stage2_results)} rankings")

    # Query the chairman model with extended timeout for complex prompts
    response = await query_model(selected_chairman, messages, timeout=180.0)
    
    # Additional logging for response
    if response is None:
        logger.error(f"Stage 3: Chairman model {selected_chairman} returned None response")

    if response is None:
        # Log detailed error information
        logger.error(
            f"Stage 3 failed: Chairman model {selected_chairman} returned None. "
            f"Prompt length: {prompt_length} chars, "
            f"Stage1 results: {len(stage1_results)}, "
            f"Stage2 results: {len(stage2_results)}"
        )
        
        # Try fallback to available models - prioritize FREE models only
        fallback_models_to_try = []
        
        # List of known free models (TESTED AND VERIFIED - priority order)
        # IMPORTANT: User must enable privacy settings at https://openrouter.ai/settings/privacy for some models
        known_free_models = [
            "amazon/nova-2-lite-v1:free",  # TESTED - works! Most reliable
            "google/gemini-2.0-flash-exp:free",  # TESTED - works!
            "google/gemma-3n-e4b-it:free",  # Verified exists
            "meta-llama/llama-3.2-3b-instruct:free",  # Verified exists
        ]
        
        # Filter council models - only include free ones
        for model in COUNCIL_MODELS:
            if model and model != selected_chairman:
                # Check if it's a known free model or has :free suffix
                if model.endswith(":free") or model in known_free_models:
                    if model not in fallback_models_to_try:
                        fallback_models_to_try.append(model)
        
        # Add other free models if not already in list
        for model in known_free_models:
            if model and model != selected_chairman and model not in fallback_models_to_try:
                fallback_models_to_try.append(model)
        
        # Try ALL fallback models in sequence until one succeeds
        # Skip models that returned 404 (don't exist) to avoid wasting time
        logger.info(f"Starting fallback sequence: will try {len(fallback_models_to_try)} free models")
        for idx, fallback_model in enumerate(fallback_models_to_try, 1):
            logger.info(f"Fallback attempt {idx}/{len(fallback_models_to_try)}: Trying {fallback_model}...")
            fallback_response = await query_model(fallback_model, messages, timeout=180.0)
            if fallback_response is not None:
                logger.info(f"✅ Fallback to {fallback_model} succeeded!")
                return {
                    "model": fallback_model,
                    "response": fallback_response.get('content', '')
                }
            else:
                # Check if it's a 404 - if so, remove from list to avoid retrying
                logger.warning(f"❌ Fallback to {fallback_model} failed, trying next...")
        
        # Final fallback if all attempts fail
        error_details = (
            f"All {len(fallback_models_to_try)} fallback models failed. "
            f"Chairman: {selected_chairman}, "
            f"Tried: {', '.join(fallback_models_to_try[:3])}, "
            f"Stage1 results: {len(stage1_results)}, "
            f"Stage2 results: {len(stage2_results)}"
        )
        logger.error(f"Stage 3: {error_details}")
        return {
            "model": selected_chairman,
            "response": f"{ERROR_CHAIRMAN_FAILED}\n\nDetails: {error_details}\n\nPlease check backend logs for specific API errors."
        }

    logger.info(f"Stage 3: Successfully received response from {selected_chairman}")
    return {
        "model": selected_chairman,
        "response": response.get('content', '')
    }


def parse_ranking_from_text(ranking_text: str) -> List[str]:
    """
    Parse the FINAL RANKING section from the model's response.

    Args:
        ranking_text: The full text response from the model

    Returns:
        List of response labels in ranked order
    """
    # Look for FINAL RANKING header
    if FINAL_RANKING_HEADER in ranking_text:
        # Extract everything after the header
        parts = ranking_text.split(FINAL_RANKING_HEADER)
        if len(parts) >= 2:
            ranking_section = parts[1]
            # Try to extract numbered list format (e.g., "1. Response A")
            numbered_matches = re.findall(NUMBERED_RANKING_PATTERN, ranking_section)
            if numbered_matches:
                # Extract just the "Response X" part
                return [re.search(RESPONSE_LABEL_PATTERN, m).group() for m in numbered_matches]

            # Fallback: Extract all "Response X" patterns in order
            matches = re.findall(RESPONSE_LABEL_PATTERN, ranking_section)
            return matches

    # Fallback: try to find any "Response X" patterns in order
    matches = re.findall(RESPONSE_LABEL_PATTERN, ranking_text)
    return matches


def calculate_aggregate_rankings(
    stage2_results: List[Dict[str, Any]],
    label_to_model: Dict[str, str]
) -> List[Dict[str, Any]]:
    """
    Calculate aggregate rankings across all models.

    Args:
        stage2_results: Rankings from each model
        label_to_model: Mapping from anonymous labels to model names

    Returns:
        List of dicts with model name and average rank, sorted best to worst
    """
    from collections import defaultdict

    # Track positions for each model
    model_positions = defaultdict(list)

    for ranking in stage2_results:
        ranking_text = ranking['ranking']

        # Parse the ranking from the structured format
        parsed_ranking = parse_ranking_from_text(ranking_text)

        for position, label in enumerate(parsed_ranking, start=1):
            if label in label_to_model:
                model_name = label_to_model[label]
                model_positions[model_name].append(position)

    # Calculate average position for each model
    aggregate = []
    for model, positions in model_positions.items():
        if positions:
            avg_rank = sum(positions) / len(positions)
            aggregate.append({
                "model": model,
                "average_rank": round(avg_rank, 2),
                "rankings_count": len(positions)
            })

    # Sort by average rank (lower is better)
    aggregate.sort(key=lambda x: x['average_rank'])

    return aggregate


async def generate_conversation_title(user_query: str) -> str:
    """
    Generate a short title for a conversation based on the first user message.

    Args:
        user_query: The first user message

    Returns:
        A short title (3-5 words)
    """
    title_prompt = f"""Generate a very short title (3-5 words maximum) that summarizes the following question.
The title should be concise and descriptive. Do not use quotes or punctuation in the title.

Question: {user_query}

Title:"""

    messages = [{"role": "user", "content": title_prompt}]

    # Use gemini-2.5-flash for title generation (fast and cheap)
    response = await query_model(TITLE_GENERATION_MODEL, messages, timeout=TITLE_GENERATION_TIMEOUT)

    if response is None:
        # Fallback to a generic title
        return DEFAULT_CONVERSATION_TITLE

    title = response.get('content', DEFAULT_CONVERSATION_TITLE).strip()

    # Clean up the title - remove quotes, limit length
    title = title.strip('"\'')

    # Truncate if too long
    if len(title) > MAX_TITLE_LENGTH:
        title = title[:MAX_TITLE_LENGTH - 3] + "..."

    return title


async def run_full_council(user_query: str, chairman_model: Optional[str] = None) -> Tuple[List, List, Dict, Dict]:
    """
    Run the complete 3-stage council process.

    Args:
        user_query: The user's question
        chairman_model: Optional chairman model override

    Returns:
        Tuple of (stage1_results, stage2_results, stage3_result, metadata)
    """
    # Stage 1: Collect individual responses
    stage1_results = await stage1_collect_responses(user_query)

    # If no models responded successfully, return error
    if not stage1_results:
        return [], [], {
            "model": "error",
            "response": ERROR_ALL_MODELS_FAILED
        }, {}

    # Stage 2: Collect rankings
    stage2_results, label_to_model = await stage2_collect_rankings(user_query, stage1_results)

    # Calculate aggregate rankings
    aggregate_rankings = calculate_aggregate_rankings(stage2_results, label_to_model)

    # Stage 3: Synthesize final answer
    stage3_result = await stage3_synthesize_final(
        user_query,
        stage1_results,
        stage2_results,
        chairman_model=chairman_model
    )

    # Prepare metadata
    metadata = {
        "label_to_model": label_to_model,
        "aggregate_rankings": aggregate_rankings
    }

    return stage1_results, stage2_results, stage3_result, metadata
