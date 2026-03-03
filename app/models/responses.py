from pydantic import BaseModel


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: float | None = None


class ChatResponse(BaseModel):
    id: str
    model: str  # The actual model used, e.g. "openai/gpt-4o"
    provider: str  # "openai", "anthropic", "google"
    content: str
    usage: Usage | None = None
    latency_ms: float = 0.0


class StreamChunk(BaseModel):
    id: str
    model: str
    provider: str
    delta: str
    finish_reason: str | None = None
    usage: Usage | None = None
