import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    # Tên model sử dụng phải được khai báo rõ trong source code
    MODEL_NAME = "llama-3.1-8b-instant"
    
    DATA_DIR = "data"
    INPUT_DIR = "input"
    OUTPUT_DIR = "output"
    LOGGING_DIR = "logging"
