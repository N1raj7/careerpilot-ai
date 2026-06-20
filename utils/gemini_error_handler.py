"""
Centralized Gemini API error handling utility.
Converts raw API exceptions into user-friendly messages while logging technical details.
"""
from config import logger
from typing import Tuple, Optional

class GeminiAPIError(Exception):
    """Custom exception for Gemini API errors with user-friendly messages."""
    def __init__(self, user_message: str, technical_details: str = None):
        self.user_message = user_message
        self.technical_details = technical_details or ""
        super().__init__(user_message)

def handle_gemini_error(error: Exception) -> Tuple[bool, str]:
    """
    Handles Gemini API exceptions and returns a user-friendly message.
    
    Args:
        error: The exception raised by the Gemini API.
        
    Returns:
        Tuple[bool, str]: (is_recoverable, user_friendly_message)
        - is_recoverable: True if the error is transient and retry might help
        - user_friendly_message: Safe message to display to the user
    """
    error_str = str(error)
    error_type = type(error).__name__
    
    # Log technical details for debugging
    logger.error(f"Gemini API Error [{error_type}]: {error_str}")
    
    # Detect quota exceeded / 429 errors
    if "429" in error_str or "quota" in error_str.lower() or "rate limit" in error_str.lower():
        logger.warning("API quota exceeded or rate limited")
        return (True, 
                "API request rate limit exceeded. Please wait a moment and try again. "
                "If this persists, your API quota may have been reached.")
    
    # Detect invalid API key / authentication errors
    if "401" in error_str or "unauthenticated" in error_str.lower() or "invalid" in error_str.lower() and "key" in error_str.lower():
        logger.warning("Authentication failed - invalid API key")
        return (False,
                "Authentication failed. Please check your API key configuration in the sidebar.")
    
    # Detect model not found errors
    if "404" in error_str or "not found" in error_str.lower() or "model" in error_str.lower():
        logger.warning("Model not found or unavailable")
        return (False,
                "The requested AI model is not available. Please check your configuration.")
    
    # Detect service unavailable errors
    if "503" in error_str or "unavailable" in error_str.lower() or "service" in error_str.lower():
        logger.warning("Gemini service temporarily unavailable")
        return (True,
                "The AI service is temporarily unavailable. Please try again in a moment.")
    
    # Detect timeout / deadline exceeded
    if "timeout" in error_str.lower() or "deadline" in error_str.lower() or "504" in error_str:
        logger.warning("Request timeout")
        return (True,
                "Request timed out. The AI service took too long to respond. Please try again.")
    
    # Detect network errors
    if any(x in error_type.lower() for x in ["connection", "network", "socket"]):
        logger.warning("Network connectivity issue")
        return (True,
                "Network error connecting to AI service. Please check your internet connection and try again.")
    
    # Generic fallback for unknown errors
    logger.error(f"Unhandled Gemini error type: {error_type}")
    return (True,
            "An error occurred while processing your request. Please try again.")

def safe_gemini_call(func, *args, **kwargs) -> Tuple[Optional[str], Optional[str]]:
    """
    Safely executes a Gemini API call with error handling.
    
    Args:
        func: The function to call (e.g., model.generate_content)
        *args, **kwargs: Arguments to pass to the function
        
    Returns:
        Tuple[Optional[str], Optional[str]]: (result, error_message)
        - result: The successful result or None if error
        - error_message: User-friendly error message or None if successful
    """
    try:
        result = func(*args, **kwargs)
        if hasattr(result, 'text'):
            return (result.text, None)
        return (str(result), None)
    except Exception as e:
        is_recoverable, user_msg = handle_gemini_error(e)
        return (None, user_msg)
