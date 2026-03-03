from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.deps import get_chat_service
from app.models.requests import ChatRequest
from app.models.responses import ChatResponse
from app.services.chat import ChatService

router = APIRouter()


async def _stream_sse(chat_service: ChatService, request: ChatRequest):
    async for chunk in chat_service.chat_stream(request):
        yield f"data: {chunk.model_dump_json()}\n\n"
    yield "data: [DONE]\n\n"


@router.post("/chat/completions", response_model=ChatResponse)
async def chat_completions(
    request: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service),
):
    if request.stream:
        return StreamingResponse(
            _stream_sse(chat_service, request),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
    return await chat_service.chat(request)
