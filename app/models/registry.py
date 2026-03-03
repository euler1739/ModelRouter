from pydantic import BaseModel


class ModelInfo(BaseModel):
    id: str  # "openai/gpt-4o"
    provider: str  # "openai"
    provider_model_id: str  # "gpt-4o"
    display_name: str
    context_window: int
    max_output_tokens: int
    input_price_per_mtok: float  # USD per 1M input tokens
    output_price_per_mtok: float  # USD per 1M output tokens
    quality_score: int  # 1-100
    latency_tier: str  # "fast", "medium", "slow"
    supports_streaming: bool = True
    supports_system_prompt: bool = True
    active: bool = True
