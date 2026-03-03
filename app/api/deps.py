from fastapi import Request

from app.registry.catalog import ModelCatalog
from app.services.chat import ChatService


def get_chat_service(request: Request) -> ChatService:
    return request.app.state.chat_service


def get_catalog(request: Request) -> ModelCatalog:
    return request.app.state.catalog
