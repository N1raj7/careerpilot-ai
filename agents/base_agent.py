import google.generativeai as genai
from typing import Dict, Any, List
from config import GEMINI_MODEL, logger, get_api_key
from utils.gemini_error_handler import handle_gemini_error

class BaseAgent:
    """
    Base Agent class that wraps the Google Gemini API.
    Designed with a standard structure to easily support future ADK/Agent SDK migrations.
    """
    def __init__(self, name: str, role: str, system_instruction: str, model_name: str = None, api_key: str = None):
        """
        Args:
            name: Human-readable name of the agent.
            role: Brief description of the agent's role.
            system_instruction: The instructions guiding the agent's behavior.
            model_name: The Gemini model to use (default: config.GEMINI_MODEL).
            api_key: The Gemini API Key (default: config.get_api_key()).
        """
        self.name = name
        self.role = role
        self.system_instruction = system_instruction
        self.model_name = model_name or GEMINI_MODEL
        self.api_key = api_key or get_api_key()
        self.model = None

    def _init_client(self, session_api_key: str = None) -> bool:
        """
        Initializes the Gemini model client.
        Uses the provided session key, instance key, or falls back to env.
        """
        api_key = session_api_key or self.api_key
        if not api_key:
            logger.warning(f"No API Key provided for Agent '{self.name}'. Gemini client initialization deferred.")
            return False
        
        try:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=self.system_instruction
            )
            return True
        except Exception as e:
            logger.error(f"Error configuring Gemini client for Agent '{self.name}': {e}")
            return False

    def run(self, user_content: str, session_api_key: str = None, temperature: float = 0.2) -> str:
        """
        Executes the agent's reasoning loop on user input.
        
        Args:
            user_content: The main text content input from the user or Coordinator.
            session_api_key: Fallback dynamic API key.
            temperature: LLM generation temperature.
            
        Returns:
            str: Generated output text or user-friendly error message.
        """
        if not self.model or session_api_key:
            success = self._init_client(session_api_key)
            if not success:
                return "Error: Gemini API key is missing. Please configure it in your environment or sidebar."
        
        try:
            # Construct a safe structure enclosing user content to prevent prompt injections
            formatted_prompt = (
                "[USER INPUT START]\n"
                f"{user_content}\n"
                "[USER INPUT END]\n"
            )
            
            generation_config = genai.types.GenerationConfig(
                temperature=temperature
            )
            
            response = self.model.generate_content(
                formatted_prompt,
                generation_config=generation_config
            )
            return response.text
        except Exception as e:
            is_recoverable, user_msg = handle_gemini_error(e)
            return user_msg
            
    def run_json(self, user_content: str, session_api_key: str = None) -> str:
        """
        Executes the agent asking for a structured JSON response.
        """
        if not self.model or session_api_key:
            success = self._init_client(session_api_key)
            if not success:
                return '{"error": "Gemini API key is missing."}'
                
        try:
            formatted_prompt = (
                "You must return response in strictly formatted JSON. Do not include markdown blocks like ```json ... ```. Just return the JSON object raw.\n"
                "[USER INPUT START]\n"
                f"{user_content}\n"
                "[USER INPUT END]\n"
            )
            
            generation_config = genai.types.GenerationConfig(
                temperature=0.1,
                response_mime_type="application/json"
            )
            
            response = self.model.generate_content(
                formatted_prompt,
                generation_config=generation_config
            )
            return response.text
        except Exception as e:
            is_recoverable, user_msg = handle_gemini_error(e)
            # For JSON calls, return error in JSON format for consistency
            return f'{{"error": "{user_msg}"}}'
