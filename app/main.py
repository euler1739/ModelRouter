import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.api.v1.chat import router as chat_router
from app.api.v1.models import router as models_router
from app.core.config import Settings
from app.core.exceptions import ModelRouterError
from app.providers.anthropic_provider import AnthropicProvider
from app.providers.google_provider import GoogleProvider
from app.providers.openai_provider import OpenAIProvider
from app.providers.registry import ProviderRegistry
from app.registry.catalog import ModelCatalog
from app.routing.metrics import MetricsCollector
from app.routing.selector import ModelSelector
from app.services.chat import ChatService

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()

    # Load model catalog
    catalog = ModelCatalog()
    catalog.load()
    logger.info("Loaded %d models from registry", len(catalog.list_all()))

    # Register available providers
    provider_registry = ProviderRegistry()
    if settings.openai_api_key:
        provider_registry.register(OpenAIProvider(settings.openai_api_key, catalog))
        logger.info("OpenAI provider registered")
    if settings.anthropic_api_key:
        provider_registry.register(AnthropicProvider(settings.anthropic_api_key, catalog))
        logger.info("Anthropic provider registered")
    if settings.google_api_key:
        provider_registry.register(GoogleProvider(settings.google_api_key, catalog))
        logger.info("Google provider registered")

    available = provider_registry.available_providers()
    if not available:
        logger.warning("No providers configured! Set API keys via environment variables.")
    else:
        logger.info("Available providers: %s", ", ".join(available))

    # Set up routing
    metrics = MetricsCollector()
    selector = ModelSelector(metrics)
    chat_service = ChatService(provider_registry, catalog, selector, metrics, settings)

    # Store in app state for dependency injection
    app.state.chat_service = chat_service
    app.state.catalog = catalog

    yield


app = FastAPI(title="Model Router", version="0.1.0", lifespan=lifespan)


@app.exception_handler(ModelRouterError)
async def model_router_error_handler(request, exc: ModelRouterError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"type": type(exc).__name__, "message": str(exc)}},
    )


@app.get("/health")
async def health():
    return {"status": "ok"}


app.include_router(chat_router, prefix="/v1")
app.include_router(models_router, prefix="/v1")
