"""Versioned API router."""

from fastapi import APIRouter

from .routes import catalog, segmentations

router = APIRouter(prefix="/api/v1")
router.include_router(catalog.router, tags=["catalog"])
router.include_router(segmentations.router, tags=["segmentations"])
