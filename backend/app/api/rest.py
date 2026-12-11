from fastapi import APIRouter, Request

from app.domain import catalog, world

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/world")
def get_world():
    return world.build_world()


@router.get("/species")
def species():
    return catalog.SPECIES


@router.get("/animals")
def animals(request: Request, species: str | None = None):
    """Available animals (catalogue view), optionally filtered by species."""
    return [a.public() for a in request.app.state.store.available(species)]
