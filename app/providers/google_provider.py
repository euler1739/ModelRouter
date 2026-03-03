import uuid
from collections.abc import AsyncIterator

from google import genai
from google.genai import types

from app.core.exceptions import ProviderError
from app.models.requests import ChatRequest
from app.models.responses import ChatResponse, StreamChunk, Usage
from app.providers.base import BaseProvider
from app.registry.catalog import ModelCatalog


class GoogleProvider(BaseProvider):
    def __init__(self, api_key: str, catalog: ModelCatalog) -> None:
        self._client = genai.Client(api_key=api_key)
        self._catalog = catalog

    @property
    def name(self) -> str:
        return "google"

    def _get_provider_model_id(self, model: str) -> str:
        info = self._catalog.get(model)
        if info is None:
            raise ProviderError(self.name, None, f"Unknown model: {model}")
        return info.provider_model_id

    def _format_contents(self, request: ChatRequest) -> tuple[str | None, list[types.Content]]:
        """Convert messages to Google's Content format.
        Returns (system_instruction, contents).
        Google uses 'model' role instead of 'assistant'.
        """
        system_text = None
        contents: list[types.Content] = []
        for m in request.messages:
            if m.role == "system":
                system_text = m.content
            else:
                role = "model" if m.role == "assistant" else "user"
                contents.append(types.Content(role=role, parts=[types.Part(text=m.content)]))
        return system_text, contents

    async def chat(self, request: ChatRequest) -> ChatResponse:
        provider_model_id = self._get_provider_model_id(request.model)
        system_text, contents = self._format_contents(request)

        config = types.GenerateContentConfig(
            max_output_tokens=request.max_tokens,
            temperature=request.temperature,
        )
        if system_text:
            config.system_instruction = system_text

        try:
            response = await self._client.aio.models.generate_content(
                model=provider_model_id,
                contents=contents,
                config=config,
            )
        except Exception as e:
            raise ProviderError(self.name, None, str(e)) from e

        content = response.text or ""
        usage = None
        if response.usage_metadata:
            prompt_tokens = response.usage_metadata.prompt_token_count or 0
            completion_tokens = response.usage_metadata.candidates_token_count or 0
            usage = Usage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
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
        system_text, contents = self._format_contents(request)
        request_id = f"mr-{uuid.uuid4().hex[:12]}"

        config = types.GenerateContentConfig(
            max_output_tokens=request.max_tokens,
            temperature=request.temperature,
        )
        if system_text:
            config.system_instruction = system_text

        try:
            async for chunk in self._client.aio.models.generate_content_stream(
                model=provider_model_id,
                contents=contents,
                config=config,
            ):
                text = chunk.text or ""
                if text:
                    yield StreamChunk(
                        id=request_id,
                        model=request.model,
                        provider=self.name,
                        delta=text,
                    )
        except Exception as e:
            raise ProviderError(self.name, None, str(e)) from e

        yield StreamChunk(
            id=request_id,
            model=request.model,
            provider=self.name,
            delta="",
            finish_reason="stop",
        )
