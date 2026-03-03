from enum import Enum

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: str  # "system", "user", "assistant"
    content: str


class RoutingStrategy(str, Enum):
    COST = "cost"
    LATENCY = "latency"
    QUALITY = "quality"


class ChatRequest(BaseModel):
    model: str  # e.g. "openai/gpt-4o", "anthropic/claude-sonnet-4-20250514", or "auto"
    messages: list[Message]
    max_tokens: int = 1024
    temperature: float = Field(default=1.0, ge=0.0, le=2.0)
    stream: bool = False
    routing_strategy: RoutingStrategy | None = None
    fallback: bool = True
