from app.models.registry import ModelInfo
from app.routing.metrics import MetricsCollector
from app.routing.strategy import (
    BaseRoutingStrategy,
    CostOptimizedStrategy,
    LatencyOptimizedStrategy,
    QualityOptimizedStrategy,
    RoutingContext,
)


class ModelSelector:
    def __init__(self, metrics: MetricsCollector) -> None:
        self._strategies: dict[str, BaseRoutingStrategy] = {
            "cost": CostOptimizedStrategy(),
            "latency": LatencyOptimizedStrategy(metrics),
            "quality": QualityOptimizedStrategy(),
        }

    def select(
        self,
        candidates: list[ModelInfo],
        strategy_name: str,
        context: RoutingContext,
    ) -> list[ModelInfo]:
        strategy = self._strategies.get(strategy_name)
        if strategy is None:
            strategy = self._strategies["quality"]
        return strategy.select(candidates, context)
