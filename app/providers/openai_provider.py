import uuid
from collections.abc import AsyncIterator

from openai import AsyncOpenAI

from app.core.exceptions import ProviderError
from app.models.requests import ChatRequest
from app.models.responses import ChatResponse, StreamChunk, Usage
from app.providers.base import BaseProvider
from app.registry.catalog import ModelCatalog


class OpenAIProvider(BaseProvider):
    def __init__(self, api_key: str, catalog: ModelCatalog) -> None:
        self._client = AsyncOpenAI(api_key=api_key)
        self._catalog = catalog

    @property
    def name(self) -> str:
        return "openai"

    def _get_provider_model_id(self, model: str) -> str:
        info = self._catalog.get(model)
        if info is None:
            raise ProviderError(self.name, None, f"Unknown model: {model}")
        return info.provider_model_id

    async def chat(self, request: ChatRequest) -> ChatResponse:
        provider_model_id = self._get_provider_model_id(request.model)
        try:
            response = await self._client.chat.completions.create(
                model=provider_model_id,
                messages=[{"role": m.role, "content": m.content} for m in request.messages],
                max_tokens=request.max_tokens,
                temperature=request.temperature,
            )
        except Exception as e:
            raise ProviderError(self.name, None, str(e)) from e

        choice = response.choices[0]
        usage = None
        if response.usage:
            usage = Usage(
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
                total_tokens=response.usage.total_tokens,
            )

        return ChatResponse(
            id=f"mr-{uuid.uuid4().hex[:12]}",
            model=request.model,
            provider=self.name,
            content=choice.message.content or "",
            usage=usage,
        )

    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[StreamChunk]:
        provider_model_id = self._get_provider_model_id(request.model)
        request_id = f"mr-{uuid.uuid4().hex[:12]}"
        try:
            stream = await self._client.chat.completions.create(
                model=provider_model_id,
                messages=[{"role": m.role, "content": m.content} for m in request.messages],
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                stream=True,
                stream_options={"include_usage": True},
            )
        except Exception as e:
            raise ProviderError(self.name, None, str(e)) from e

        async for chunk in stream:
            if chunk.choices:
                choice = chunk.choices[0]
                if choice.delta and choice.delta.content:
                    yield StreamChunk(
                        id=request_id,
                        model=request.model,
                        provider=self.name,
                        delta=choice.delta.content,
                        finish_reason=choice.finish_reason,
                    )
                elif choice.finish_reason:
                    yield StreamChunk(
                        id=request_id,
                        model=request.model,
                        provider=self.name,
                        delta="",
                        finish_reason=choice.finish_reason,
                    )
            if chunk.usage:
                yield StreamChunk(
                    id=request_id,
                    model=request.model,
                    provider=self.name,
                    delta="",
                    finish_reason="stop",
                    usage=Usage(
                        prompt_tokens=chunk.usage.prompt_tokens,
                        completion_tokens=chunk.usage.completion_tokens,
                        total_tokens=chunk.usage.total_tokens,
                    ),
                )
