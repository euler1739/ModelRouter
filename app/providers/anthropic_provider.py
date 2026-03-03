import uuid
from collections.abc import AsyncIterator

import anthropic

from app.core.exceptions import ProviderError
from app.models.requests import ChatRequest
from app.models.responses import ChatResponse, StreamChunk, Usage
from app.providers.base import BaseProvider
from app.registry.catalog import ModelCatalog


class AnthropicProvider(BaseProvider):
    def __init__(self, api_key: str, catalog: ModelCatalog) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._catalog = catalog

    @property
    def name(self) -> str:
        return "anthropic"

    def _get_provider_model_id(self, model: str) -> str:
        info = self._catalog.get(model)
        if info is None:
            raise ProviderError(self.name, None, f"Unknown model: {model}")
        return info.provider_model_id

    def _extract_system_and_messages(
        self, request: ChatRequest
    ) -> tuple[str | None, list[dict]]:
        """Anthropic takes system as a top-level param, not in messages."""
        system_text = None
        messages = []
        for m in request.messages:
            if m.role == "system":
                system_text = m.content
            else:
                messages.append({"role": m.role, "content": m.content})
        return system_text, messages

    async def chat(self, request: ChatRequest) -> ChatResponse:
        provider_model_id = self._get_provider_model_id(request.model)
        system_text, messages = self._extract_system_and_messages(request)

        kwargs: dict = {
            "model": provider_model_id,
            "messages": messages,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
        }
        if system_text:
            kwargs["system"] = system_text

        try:
            response = await self._client.messages.create(**kwargs)
        except Exception as e:
            raise ProviderError(self.name, None, str(e)) from e

        content = ""
        for block in response.content:
            if block.type == "text":
                content += block.text

        usage = Usage(
            prompt_tokens=response.usage.input_tokens,
            completion_tokens=response.usage.output_tokens,
            total_tokens=response.usage.input_tokens + response.usage.output_tokens,
        )

        return ChatResponse(
            id=f"mr-{uuid.uuid4().hex[:12]}",
            model=request.model,
            provider=self.name,
            content=content,
            usage=usage,
        )

    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[StreamChunk]:
        provider_model_id = self._get_provider_model_id(request.model)
        system_text, messages = self._extract_system_and_messages(request)
        request_id = f"mr-{uuid.uuid4().hex[:12]}"

        kwargs: dict = {
            "model": provider_model_id,
            "messages": messages,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
        }
        if system_text:
            kwargs["system"] = system_text

        try:
            async with self._client.messages.stream(**kwargs) as stream:
                async for text in stream.text_stream:
                    yield StreamChunk(
                        id=request_id,
                        model=request.model,
                        provider=self.name,
                        delta=text,
                    )
                final = await stream.get_final_message()
                yield StreamChunk(
                    id=request_id,
                    model=request.model,
                    provider=self.name,
                    delta="",
                    finish_reason=final.stop_reason or "stop",
                    usage=Usage(
                        prompt_tokens=final.usage.input_tokens,
                        completion_tokens=final.usage.output_tokens,
                        total_tokens=final.usage.input_tokens + final.usage.output_tokens,
                    ),
                )
        except Exception as e:
            raise ProviderError(self.name, None, str(e)) from e
