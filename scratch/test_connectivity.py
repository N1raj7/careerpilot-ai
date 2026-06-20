import os
import sys
import google.generativeai as genai
from dotenv import load_dotenv

def test_connectivity():
    print("--- Environment & API Key Verification ---")
    
    # Set console encoding to UTF-8 to prevent encoding crashes on Windows
    sys.stdout.reconfigure(encoding='utf-8')
    
    # Check if .env file exists
    env_exists = os.path.exists(".env")
    print(f"1. '.env' file exists in workspace: {env_exists}")
    
    # Load env
    load_dotenv()
    
    # Check key
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("2. GEMINI_API_KEY status: MISSING")
        return
        
    masked_key = api_key[:6] + "..." + api_key[-4:] if len(api_key) > 10 else "Short Key"
    print(f"2. GEMINI_API_KEY status: FOUND (Masked: {masked_key})")
    
    # List Models
    print("\n--- Listing Accessible Gemini Models ---")
    try:
        genai.configure(api_key=api_key)
        models = list(genai.list_models())
        print(f"Successfully retrieved {len(models)} models:")
        for m in models:
            print(f" - {m.name} (supports: {m.supported_generation_methods})")
            
        print("\n--- Testing Content Generation with gemini-3.5-flash ---")
        model = genai.GenerativeModel('gemini-3.5-flash')
        response = model.generate_content("Verify connection. Reply with: Connectivity OK!")
        print(f"Response: {response.text.strip()}")
        print("\n[SUCCESS] Gemini Connectivity verified!")
    except Exception as e:
        print(f"\n[FAILURE] Connectivity test failed: {e}")

if __name__ == "__main__":
    test_connectivity()
