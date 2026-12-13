"""Interactive laboratory, deterministic simulation engine, saved states, and 3D assets routes."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.security import sanitize_user_text
from app.database.seed import sync_simulation_catalog
from app.database.session import get_db
from app.engines.simulation_engine import (
    SIMULATION_CATALOG,
    SIMULATIONS_BY_SLUG,
    compute_simulation_results,
)
from app.integrations.media_pipeline import Generative3DAdapter
from app.integrations.storage import get_object_storage
from app.models.laboratory import Simulation, SimulationSavedState, ThreeDAsset
from app.models.user import User
from app.schemas.common import ApiResponse, PaginatedResponse, build_pagination
from app.schemas.learning import (
    Generative3DRequest,
    SimulationCalculateRequest,
    SimulationDetailRead,
    SimulationRead,
    SimulationSavedStateCreate,
    SimulationSavedStateRead,
    ThreeDAssetRead,
)

visualizations_router = APIRouter(prefix="/visualizations", tags=["Visualizations"])
simulations_router = APIRouter(prefix="/simulations", tags=["Simulations"])
assets_router = APIRouter(prefix="/assets", tags=["3D Assets"])


@visualizations_router.get("/status", response_model=ApiResponse[dict[str, Any]])
def visualization_status() -> ApiResponse[dict[str, Any]]:
    gen3d = Generative3DAdapter().capabilities()
    return ApiResponse(
        data={
            "threejs_interactive_ready": True,
            "procedural_simulations_count": len(SIMULATION_CATALOG),
            "ai_generated_3d_pipeline_ready": gen3d["external_worker_configured"]
            or gen3d["blender_cli_available"],
            "planned_engines": [
                "Three.js + React Three Fiber",
                "SymPy Deterministic Solver",
                "Blender CLI (optional)",
                "TRELLIS GPU Adapter (optional)",
            ],
            "generative_3d": gen3d,
        }
    )


@simulations_router.get("", response_model=PaginatedResponse[SimulationRead])
def list_simulations(
    domain: str | None = Query(default=None, max_length=48),
    q: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[SimulationRead]:
    # Ensure upgraded databases immediately reflect the full Prompt 03 simulation library
    sync_simulation_catalog(db)

    stmt = select(Simulation)
    count_stmt = select(func.count(Simulation.id))
    if domain and domain != "all":
        stmt = stmt.where(Simulation.domain == domain.strip().lower())
        count_stmt = count_stmt.where(Simulation.domain == domain.strip().lower())
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        cond = or_(Simulation.title.ilike(pattern), Simulation.description.ilike(pattern))
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    total = int(db.scalar(count_stmt) or 0)
    rows = db.scalars(
        stmt.order_by(Simulation.domain.asc(), Simulation.title.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return PaginatedResponse(
        data=[SimulationRead.model_validate(r) for r in rows],
        pagination=build_pagination(page, page_size, total),
    )


@simulations_router.get("/{slug}", response_model=ApiResponse[SimulationDetailRead])
def get_simulation(slug: str, db: Session = Depends(get_db)) -> ApiResponse[SimulationDetailRead]:
    sync_simulation_catalog(db)
    sim = db.scalar(select(Simulation).where(Simulation.slug == slug))
    if not sim:
        raise NotFoundError("Simulation not found.")
    defn = SIMULATIONS_BY_SLUG.get(slug)
    base = SimulationRead.model_validate(sim).model_dump()
    if defn is not None:
        base.update(
            {
                "equations": defn.equations,
                "assumptions": defn.assumptions,
                "simplifications": defn.simplifications,
                "learning_objectives": defn.learning_objectives,
                "related_questions": defn.related_questions,
                "legend": defn.legend,
            }
        )
    return ApiResponse(data=SimulationDetailRead.model_validate(base))


@simulations_router.post("/{slug}/calculate", response_model=ApiResponse[dict[str, Any]])
def calculate_simulation(
    slug: str,
    payload: SimulationCalculateRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, Any]]:
    sim = db.scalar(select(Simulation).where(Simulation.slug == slug))
    if not sim:
        sync_simulation_catalog(db)
        sim = db.scalar(select(Simulation).where(Simulation.slug == slug))
    if not sim:
        raise NotFoundError("Simulation not found.")

    result = compute_simulation_results(slug, payload.parameters)
    return ApiResponse(data=result)


@simulations_router.get(
    "/{slug}/states", response_model=ApiResponse[list[SimulationSavedStateRead]]
)
def list_saved_states(
    slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[list[SimulationSavedStateRead]]:
    rows = db.scalars(
        select(SimulationSavedState)
        .where(
            SimulationSavedState.user_id == current_user.id,
            SimulationSavedState.simulation_slug == slug,
        )
        .order_by(SimulationSavedState.created_at.desc())
    ).all()
    return ApiResponse(data=[SimulationSavedStateRead.model_validate(r) for r in rows])


@simulations_router.post(
    "/{slug}/states",
    response_model=ApiResponse[SimulationSavedStateRead],
    status_code=status.HTTP_201_CREATED,
)
def save_simulation_state(
    slug: str,
    payload: SimulationSavedStateCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[SimulationSavedStateRead]:
    sync_simulation_catalog(db)
    sim = db.scalar(select(Simulation).where(Simulation.slug == slug))
    if not sim:
        raise NotFoundError("Simulation not found.")

    computed = compute_simulation_results(slug, payload.parameters)
    state_row = SimulationSavedState(
        user_id=current_user.id,
        simulation_id=sim.id,
        simulation_slug=sim.slug,
        title=sanitize_user_text(payload.title),
        parameters=computed["params"],
        computed_outputs=computed,
        notes=sanitize_user_text(payload.notes) if payload.notes else None,
    )
    db.add(state_row)
    db.commit()
    db.refresh(state_row)
    return ApiResponse(
        data=SimulationSavedStateRead.model_validate(state_row),
        message="Simulation state saved.",
    )


@simulations_router.delete("/states/{state_id}", response_model=ApiResponse[dict[str, bool]])
def delete_saved_state(
    state_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, bool]]:
    row = db.get(SimulationSavedState, state_id)
    if not row:
        raise NotFoundError("Saved simulation state not found.")
    if row.user_id != current_user.id:
        raise ForbiddenError("You do not have access to this saved simulation state.")
    db.delete(row)
    db.commit()
    return ApiResponse(data={"deleted": True}, message="Saved state deleted.")


@assets_router.get("", response_model=PaginatedResponse[ThreeDAssetRead])
def list_3d_assets(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ThreeDAssetRead]:
    total = int(db.scalar(select(func.count(ThreeDAsset.id))) or 0)
    rows = db.scalars(select(ThreeDAsset).offset((page - 1) * page_size).limit(page_size)).all()
    return PaginatedResponse(
        data=[ThreeDAssetRead.model_validate(r) for r in rows],
        pagination=build_pagination(page, page_size, total),
    )


@assets_router.post("/generate", response_model=ApiResponse[dict[str, Any]])
def request_generative_3d_asset(
    payload: Generative3DRequest,
    current_user: User = Depends(get_current_user),
) -> ApiResponse[dict[str, Any]]:
    caps = Generative3DAdapter().capabilities()
    if payload.provider == "hunyuan3d":
        return ApiResponse(
            data={
                "accepted": False,
                "status": "restricted_license",
                "provider": "hunyuan3d",
                "capabilities": caps,
                "message": (
                    "Hunyuan3D weights carry Tencent Community License restrictions "
                    "(EU/UK/KR excluded) and are disabled by default. Use procedural "
                    "3D scenes or an authorized TRELLIS worker."
                ),
            }
        )
    if not caps["external_worker_configured"] and not caps["blender_cli_available"]:
        return ApiResponse(
            data={
                "accepted": False,
                "status": "unavailable_without_gpu_worker",
                "provider": payload.provider,
                "capabilities": caps,
                "message": (
                    "External GPU 3D worker (GENERATIVE_3D_ENDPOINT_URL) or Blender CLI "
                    "(BLENDER_BIN) is not configured on this host. Procedural Three.js "
                    "educational scenes remain active."
                ),
            }
        )
    return ApiResponse(
        data={
            "accepted": True,
            "status": "queued",
            "provider": payload.provider,
            "prompt": sanitize_user_text(payload.prompt),
            "capabilities": caps,
        }
    )


@assets_router.get("/{asset_id}/glb")
def download_3d_asset_glb(
    asset_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    asset = db.get(ThreeDAsset, asset_id)
    if not asset:
        raise NotFoundError("3D asset not found.")
    if asset.user_id is not None and asset.user_id != current_user.id:
        raise ForbiddenError("You do not have access to this 3D asset.")
    storage = get_object_storage()
    path = storage.resolve_local_path(asset.storage_key) if asset.storage_key else None
    if not path or not path.exists():
        raise NotFoundError("Stored GLB asset file not found on disk.")
    return Response(
        content=path.read_bytes(),
        media_type="model/gltf-binary",
        headers={"Content-Disposition": f'attachment; filename="{asset.slug}.glb"'},
    )
