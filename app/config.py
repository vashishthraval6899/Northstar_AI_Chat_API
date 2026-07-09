"""
config.py

Central place for all configuration, loaded from environment variables
(or a local .env file during development) via pydantic-settings.

Nothing sensitive (API keys) is hardcoded here — you provide it via .env.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Which provider to use: "groq" (free, default) or "openai" (paid).
    llm_provider: str = "groq"

    # --- Groq (OpenAI-compatible, free tier: console.groq.com) ---
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    groq_base_url: str = "https://api.groq.com/openai/v1"

    # --- OpenAI (optional paid alternative) ---
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # --- Generation settings ---
    temperature: float = 0.4
    max_tokens: int = 1200

    # --- API server settings ---
    allowed_origins: str = "*"  # comma-separated list, or "*" for all

    # --- Conversation memory settings ---
    # Max number of stored messages (user+assistant turns) kept per session.
    # Older messages are dropped first. Keep this modest — every stored
    # message gets resent (and re-billed against rate limits) on every
    # follow-up question in that session.
    max_history_messages: int = 20
    # Idle sessions older than this are evicted automatically.
    session_ttl_minutes: int = 60

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
