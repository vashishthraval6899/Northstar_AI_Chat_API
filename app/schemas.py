"""
schemas.py

Request/response models for the Chat API, validated automatically by FastAPI.
"""

from typing import List, Optional, Union
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: Optional[str] = Field(
        None,
        description="Reuse the session_id returned by a previous /chat response to continue "
        "that conversation with memory of earlier turns. Omit it to start a new conversation.",
    )
    business_context: Optional[Union[dict, list, str]] = Field(
        None,
        description="Structured Business Context JSON from the Northstar Business Analysis Engine. "
        "Required on the first message of a new session. Optional on later messages in the same "
        "session — only send it again if the underlying data actually changed.",
    )
    user_question: str = Field(
        ...,
        min_length=1,
        description="The business owner's question.",
    )


class ChatResponse(BaseModel):
    session_id: str = Field(..., description="Pass this back in your next request to continue the conversation.")
    answer: str
    provider: str
    model: str


class HealthResponse(BaseModel):
    status: str
    provider: str
    model: str


class ResetResponse(BaseModel):
    session_id: str
    reset: bool


class HistoryResponse(BaseModel):
    session_id: str
    messages: List[dict]
