from pathlib import Path

import yaml

from app.models.registry import ModelInfo


class ModelCatalog:
    def __init__(self) -> None:
        self._models: dict[str, ModelInfo] = {}

    def load(self, yaml_path: Path | None = None) -> None:
        if yaml_path is None:
            yaml_path = Path(__file__).parent / "data" / "models.yaml"
        with open(yaml_path) as f:
            data = yaml.safe_load(f)
        for entry in data["models"]:
            info = ModelInfo(**entry)
            self._models[info.id] = info

    def get(self, model_id: str) -> ModelInfo | None:
        return self._models.get(model_id)

    def list_all(self, active_only: bool = True) -> list[ModelInfo]:
        models = list(self._models.values())
        if active_only:
            models = [m for m in models if m.active]
        return models

    def list_by_provider(self, provider: str) -> list[ModelInfo]:
        return [m for m in self._models.values() if m.provider == provider and m.active]

    def get_candidates_for_routing(self, available_providers: set[str]) -> list[ModelInfo]:
        """Return all active models whose provider is currently available."""
        return [
            m for m in self._models.values()
            if m.active and m.provider in available_providers
        ]
