import os
import re
from typing import Tuple
from config import UPLOAD_DIR, logger

# Common prompt injection patterns (case-insensitive checks)
PROMPT_INJECTION_PATTERNS = [
    r"ignore (all )?previous instructions",
    r"system override",
    r"bypass restrictions",
    r"developer mode",
    r"new instructions:",
    r"you are now a",
    r"ignore the rules",
    r"forget what you were told",
    r"acting as a",
    r"stop matching criteria"
]

def sanitize_input(text: str) -> Tuple[str, bool]:
    """
    Sanitizes user input and checks for potential prompt injection attempts.
    
    Returns:
        Tuple[str, bool]: The original/cleaned text, and a boolean indicating if injection was detected.
    """
    if not text:
        return "", False

    # Check for known prompt injection signatures
    detected = False
    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            logger.warning(f"Potential prompt injection detected matching pattern: {pattern}")
            detected = True
            break
            
    # Simple trimming and sanitization of generic HTML or executable scripts if present
    cleaned_text = re.sub(r"<script.*?>.*?</script>", "", text, flags=re.DOTALL | re.IGNORECASE)
    
    return cleaned_text, detected

def validate_safe_path(filepath: str, base_dir: str = UPLOAD_DIR) -> bool:
    """
    Validates that a file path is safe and strictly resides inside the designated base directory.
    This prevents Directory Traversal (LFI) attacks.
    
    Args:
        filepath: The path to check.
        base_dir: The directory that filepath must reside in.
        
    Returns:
        bool: True if safe, False otherwise.
    """
    try:
        # Resolve absolute paths to eliminate '..' and symlinks
        abs_base = os.path.abspath(base_dir)
        abs_target = os.path.abspath(filepath)
        
        # Check if the target path starts with the base path
        # Common prefix must match the base directory path
        return os.path.commonpath([abs_base, abs_target]) == abs_base
    except Exception as e:
        logger.error(f"Error validating path safety for {filepath}: {e}")
        return False

def sanitize_filename(filename: str) -> str:
    """
    Sanitizes a filename to prevent traversal and command injections.
    Only allows alphanumeric characters, underscores, dashes, and single dots.
    """
    # Keep only safe characters
    filename = os.path.basename(filename)
    filename = re.sub(r"[^\w\.\-]", "_", filename)
    # Remove leading dots or multiple dots
    filename = re.sub(r"\.+", ".", filename)
    if filename.startswith("."):
        filename = "safe_" + filename
    return filename
