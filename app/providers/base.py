from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from app.models.requests import ChatRequest
from app.models.responses import ChatResponse, StreamChunk


class BaseProvider(ABC):
    """Contract that every provider adapter must implement."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider identifier, e.g. 'openai', 'anthropic', 'google'."""
        ...

    @abstractmethod
    async def chat(self, request: ChatRequest) -> ChatResponse:
        """Non-streaming chat completion."""
        ...

    @abstractmethod
    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[StreamChunk]:
        """Streaming chat completion. Yields StreamChunk objects."""
        ...
