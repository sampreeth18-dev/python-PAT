"""Configuration management for the application"""
import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # GitHub Configuration
    github_token: str = os.getenv("GITHUB_TOKEN", "")
    
    # API Configuration
    api_port: int = int(os.getenv("API_PORT", "8000"))
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    
    # LLM Configuration
    llm_provider: str = os.getenv("LLM_PROVIDER", "openai")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "mistral")
    # Opencode.ai configuration
    opencode_api_key: str = os.getenv("OPENCODE_API_KEY", "")
    opencode_base_url: str = os.getenv("OPENCODE_BASE_URL", "https://api.opencode.ai")
    opencode_model: str = os.getenv("OPENCODE_MODEL", "minimax-m2.5-free")
    # YepAPI configuration
    yepapi_api_key: str = os.getenv("YEPAPI_API_KEY", "")
    yepapi_base_url: str = os.getenv("YEPAPI_BASE_URL", "https://api.yepapi.ai")
    yepapi_model: str = os.getenv("YEPAPI_MODEL", "gpt-4o")
    # Google Gemini API configuration
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_base_url: str = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Create global settings instance
settings = Settings()
