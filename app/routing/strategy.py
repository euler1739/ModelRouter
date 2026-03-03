from abc import ABC, abstractmethod

from pydantic import BaseModel

from app.models.registry import ModelInfo
from app.models.requests import Message
from app.routing.metrics import MetricsCollector


class RoutingContext(BaseModel):
    messages: list[Message]
    max_tokens: int
    estimated_input_tokens: int
    stream: bool

    @classmethod
    def from_request(cls, request: "ChatRequest") -> "RoutingContext":  # noqa: F821
        # Rough estimate: ~4 chars per token
        estimated_input = sum(len(m.content) for m in request.messages) // 4
        return cls(
            messages=request.messages,
            max_tokens=request.max_tokens,
            estimated_input_tokens=max(estimated_input, 1),
            stream=request.stream,
        )


class BaseRoutingStrategy(ABC):
    @abstractmethod
    def select(
        self, candidates: list[ModelInfo], context: RoutingContext
    ) -> list[ModelInfo]:
        """Return candidates sorted by preference (best first)."""
        ...


class CostOptimizedStrategy(BaseRoutingStrategy):
    def select(
        self, candidates: list[ModelInfo], context: RoutingContext
    ) -> list[ModelInfo]:
        def estimated_cost(m: ModelInfo) -> float:
            input_cost = (context.estimated_input_tokens / 1_000_000) * m.input_price_per_mtok
            output_cost = (context.max_tokens / 1_000_000) * m.output_price_per_mtok
            return input_cost + output_cost

        return sorted(candidates, key=estimated_cost)


class LatencyOptimizedStrategy(BaseRoutingStrategy):
    def __init__(self, metrics: MetricsCollector) -> None:
        self._metrics = metrics

    def select(
        self, candidates: list[ModelInfo], context: RoutingContext
    ) -> list[ModelInfo]:
        tier_order = {"fast": 0, "medium": 1, "slow": 2}

        def latency_key(m: ModelInfo) -> float:
            observed = self._metrics.get_p50_latency(m.id)
            if observed is not None:
                return observed
            return tier_order.get(m.latency_tier, 1) * 1000.0

        return sorted(candidates, key=latency_key)


class QualityOptimizedStrategy(BaseRoutingStrategy):
    def select(
        self, candidates: list[ModelInfo], context: RoutingContext
    ) -> list[ModelInfo]:
        return sorted(candidates, key=lambda m: m.quality_score, reverse=True)
