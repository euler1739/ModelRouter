from fastapi import APIRouter, Depends

from app.api.deps import get_catalog
from app.models.registry import ModelInfo
from app.registry.catalog import ModelCatalog

router = APIRouter()


@router.get("/models", response_model=list[ModelInfo])
async def list_models(catalog: ModelCatalog = Depends(get_catalog)):
    return catalog.list_all()
