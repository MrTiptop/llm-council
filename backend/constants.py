"""Constants used throughout the LLM Council backend."""

# Ranking parsing constants
FINAL_RANKING_HEADER = "FINAL RANKING:"
RESPONSE_LABEL_PATTERN = r'Response [A-Z]'
NUMBERED_RANKING_PATTERN = r'\d+\.\s*Response [A-Z]'

# Error messages
ERROR_ALL_MODELS_FAILED = "All models failed to respond. Please try again."
ERROR_CHAIRMAN_FAILED = "Error: Unable to generate final synthesis. Please check backend logs for details."
ERROR_CONVERSATION_NOT_FOUND = "Conversation not found"

# Default values
DEFAULT_CONVERSATION_TITLE = "New Conversation"
TITLE_GENERATION_MODEL = "google/gemini-2.5-flash"
TITLE_GENERATION_TIMEOUT = 30.0

# Validation limits
MAX_MESSAGE_LENGTH = 100000  # ~100KB
MAX_TITLE_LENGTH = 50
MIN_MESSAGE_LENGTH = 1

