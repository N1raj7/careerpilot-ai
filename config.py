import os
import logging
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("careerpilot-ai")

# Configuration settings
UPLOAD_DIR = os.path.join(os.getcwd(), "data", "uploads")
FAISS_DIR = os.path.join(os.getcwd(), "data", "faiss")

# Ensure required directories exist
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(FAISS_DIR, exist_ok=True)

# Default Model Selection (Flexible to override via config/env)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
EMBEDDING_MODEL = "text-embedding-004"

# Retrieve API Key
def get_api_key():
    """Retrieve the Gemini API key from environment variables or local streamlit session state."""
    # Try environment variable first
    api_key = os.getenv("GEMINI_API_KEY")
    return api_key
