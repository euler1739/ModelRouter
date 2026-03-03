from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Provider API keys
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    google_api_key: str = ""

    # Server config
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # Routing defaults
    default_routing_strategy: str = "quality"
    default_max_tokens: int = 1024

    # Resilience
    provider_timeout_seconds: float = 60.0
    max_retries: int = 2
    fallback_enabled: bool = True

    # Optional: API key for authenticating clients of this service
    api_key: str = ""

    model_config = {"env_file": ".env", "env_prefix": "MODEL_ROUTER_"}
