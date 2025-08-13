# config.py
# Loads secrets from environment (and .env during development).
# Supports GEMMA_API_KEY, GEMINI_API_KEY or GOOGLE_API_KEY (in that order).
# Also allow customizing model via GEMMA_MODEL.

from dotenv import load_dotenv
import os

load_dotenv()  # read .env if present (dev only)

# Check multiple env var names (user said "gemma api key" so we accept GEMMA_API_KEY)
API_KEY = os.getenv("GEMMA_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
MODEL_NAME = os.getenv("GEMMA_MODEL") or os.getenv("GEMINI_MODEL") or os.getenv("GENAI_MODEL") or "gemma-3"

def get_api_key():
    # DO NOT log or print the key anywhere
    return API_KEY

def has_api_key():
    return bool(API_KEY)

def get_model_name():
    return MODEL_NAME
