"""
Configuration management for Turn Engine.
Loads settings from environment variables with proper defaults.
"""
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenAI Configuration
    openai_api_key: str = Field(..., description="OpenAI API key")
    model: str = Field(default="gpt-4o-mini", description="OpenAI model to use")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="LLM temperature")
    max_tokens: int = Field(default=500, gt=0, description="Maximum tokens for LLM response")
    
    # API Security
    turn_api_key: str = Field(..., description="API key for authentication")
    
    # Redis Configuration
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis connection URL")
    
    # Session Configuration
    session_ttl: int = Field(default=7200, gt=0, description="Session TTL in seconds (default 2 hours)")
    
    # Server Configuration
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, gt=0, lt=65536, description="Server port")
    log_level: str = Field(default="INFO", description="Logging level")
    
    # Environment
    environment: str = Field(default="development", description="Environment name")
    
    # LLM Retry Configuration
    llm_max_retries: int = Field(default=1, ge=0, description="Maximum LLM retries on invalid JSON")
    llm_timeout: int = Field(default=30, gt=0, description="LLM request timeout in seconds")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()

