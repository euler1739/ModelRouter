import asyncio
import time
from collections.abc import AsyncIterator

from app.core.config import Settings
from app.core.exceptions import AllProvidersFailedError, ModelNotFoundError
from app.models.registry import ModelInfo
from app.models.requests import ChatRequest
from app.models.responses import ChatResponse, StreamChunk
from app.providers.registry import ProviderRegistry
from app.registry.catalog import ModelCatalog
from app.routing.metrics import MetricsCollector
from app.routing.selector import ModelSelector
from app.routing.strategy import RoutingContext


class ChatService:
    def __init__(
        self,
        provider_registry: ProviderRegistry,
        catalog: ModelCatalog,
        selector: ModelSelector,
        metrics: MetricsCollector,
        settings: Settings,
    ) -> None:
        self._providers = provider_registry
        self._catalog = catalog
        self._selector = selector
        self._metrics = metrics
        self._settings = settings

    def _resolve_models(self, request: ChatRequest) -> list[ModelInfo]:
        if request.model == "auto":
            available = self._providers.available_providers()
            candidates = self._catalog.get_candidates_for_routing(available)
            if not candidates:
                raise ModelNotFoundError("No models available for routing")
            strategy_name = (
                request.routing_strategy.value
                if request.routing_strategy
                else self._settings.default_routing_strategy
            )
            context = RoutingContext.from_request(request)
            return self._selector.select(candidates, strategy_name, context)

        model_info = self._catalog.get(request.model)
        if model_info is None:
            raise ModelNotFoundError(f"Unknown model: {request.model}")

        if request.fallback:
            available = self._providers.available_providers()
            all_candidates = self._catalog.get_candidates_for_routing(available)
            others = sorted(
                [m for m in all_candidates if m.id != model_info.id],
                key=lambda m: m.quality_score,
                reverse=True,
            )
            return [model_info] + others

        return [model_info]

    async def chat(self, request: ChatRequest) -> ChatResponse:
        models_to_try = self._resolve_models(request)
        errors: list[Exception] = []

        for model_info in models_to_try:
            provider = self._providers.get(model_info.provider)
            if provider is None:
                continue

            routed_request = request.model_copy(update={"model": model_info.id})
            start = time.monotonic()
            try:
                response = await asyncio.wait_for(
                    provider.chat(routed_request),
                    timeout=self._settings.provider_timeout_seconds,
                )
                latency_ms = (time.monotonic() - start) * 1000
                response.latency_ms = latency_ms
                self._metrics.record_latency(model_info.id, latency_ms)
                self._metrics.record_result(model_info.id, success=True)

                # Calculate estimated cost
                if response.usage and model_info:
                    input_cost = (response.usage.prompt_tokens / 1_000_000) * model_info.input_price_per_mtok
                    output_cost = (response.usage.completion_tokens / 1_000_000) * model_info.output_price_per_mtok
                    response.usage.estimated_cost_usd = round(input_cost + output_cost, 8)

                return response
            except Exception as e:
                self._metrics.record_result(model_info.id, success=False)
                errors.append(e)
                if not request.fallback:
                    raise
                continue

        raise AllProvidersFailedError(errors)

    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[StreamChunk]:
        # For streaming, we try the first model only (no mid-stream fallback)
        models_to_try = self._resolve_models(request)
        errors: list[Exception] = []

        for model_info in models_to_try:
            provider = self._providers.get(model_info.provider)
            if provider is None:
                continue

            routed_request = request.model_copy(update={"model": model_info.id})
            start = time.monotonic()
            try:
                async for chunk in provider.chat_stream(routed_request):
                    yield chunk
                latency_ms = (time.monotonic() - start) * 1000
                self._metrics.record_latency(model_info.id, latency_ms)
                self._metrics.record_result(model_info.id, success=True)
                return
            except Exception as e:
                self._metrics.record_result(model_info.id, success=False)
                errors.append(e)
                if not request.fallback:
                    raise
                continue

        raise AllProvidersFailedError(errors)
