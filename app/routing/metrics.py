from collections import defaultdict, deque


class MetricsCollector:
    def __init__(self, window_size: int = 100) -> None:
        self._latencies: dict[str, deque[float]] = defaultdict(
            lambda: deque(maxlen=window_size)
        )
        self._successes: dict[str, deque[bool]] = defaultdict(
            lambda: deque(maxlen=window_size)
        )

    def record_latency(self, model_id: str, latency_ms: float) -> None:
        self._latencies[model_id].append(latency_ms)

    def record_result(self, model_id: str, success: bool) -> None:
        self._successes[model_id].append(success)

    def get_p50_latency(self, model_id: str) -> float | None:
        data = self._latencies.get(model_id)
        if not data or len(data) < 5:
            return None
        sorted_data = sorted(data)
        return sorted_data[len(sorted_data) // 2]

    def get_success_rate(self, model_id: str) -> float | None:
        data = self._successes.get(model_id)
        if not data:
            return None
        return sum(data) / len(data)
