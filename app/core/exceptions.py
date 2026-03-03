class ModelRouterError(Exception):
    """Base exception for all Model Router errors."""

    status_code: int = 500


class ProviderError(ModelRouterError):
    """A provider returned an error."""

    status_code = 502

    def __init__(self, provider: str, upstream_status: int | None, message: str):
        self.provider = provider
        self.upstream_status = upstream_status
        super().__init__(f"[{provider}] {message}")


class ModelNotFoundError(ModelRouterError):
    """Requested model does not exist in the registry."""

    status_code = 404


class ProviderUnavailableError(ModelRouterError):
    """Provider is not configured or is unavailable."""

    status_code = 503


class AllProvidersFailedError(ModelRouterError):
    """All providers (including fallbacks) failed."""

    status_code = 502

    def __init__(self, errors: list[Exception]):
        self.errors = errors
        details = "; ".join(str(e) for e in errors)
        super().__init__(f"All providers failed: {details}")
