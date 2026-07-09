"""
llm_client.py

Thin wrapper that returns an OpenAI-SDK client pointed at whichever provider
is configured (Groq by default, since Groq exposes an OpenAI-compatible
endpoint and has a genuinely free tier with no credit card required).

Because Groq's API is OpenAI-compatible, switching providers is just a
matter of changing the base_url + api_key + model — no code changes needed
anywhere else in the app.
"""

from openai import OpenAI
from app.config import settings


def get_client() -> OpenAI:
    if settings.llm_provider == "groq":
        if not settings.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY is not set. Get a free key at https://console.groq.com "
                "and add it to your .env file."
            )
        return OpenAI(api_key=settings.groq_api_key, base_url=settings.groq_base_url)

    if settings.llm_provider == "openai":
        if not settings.openai_api_key:
            raise ValueError(
                "OPENAI_API_KEY is not set. Add it to your .env file, "
                "or set LLM_PROVIDER=groq to use the free Groq tier instead."
            )
        return OpenAI(api_key=settings.openai_api_key)

    raise ValueError(f"Unknown LLM_PROVIDER '{settings.llm_provider}'. Use 'groq' or 'openai'.")


def get_model() -> str:
    if settings.llm_provider == "groq":
        return settings.groq_model
    if settings.llm_provider == "openai":
        return settings.openai_model
    raise ValueError(f"Unknown LLM_PROVIDER '{settings.llm_provider}'. Use 'groq' or 'openai'.")
