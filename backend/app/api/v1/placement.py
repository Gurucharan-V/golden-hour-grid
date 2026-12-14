from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional

from app.core.database import get_db
from app.models.placement_run import PlacementRun
from app.schemas.placement import PlacementRunRequest, PlacementRunResponse, PlacementRunListResponse
from app.services.placement_optimizer import PlacementOptimizer

router = APIRouter()


@router.post("/run", response_model=PlacementRunResponse)
async def run_placement_optimization(
    request: PlacementRunRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Run placement optimization (async via background task)"""
    # Create run record
    run = PlacementRun(
        corridor_id=request.corridor_id,
        name=request.name,
        algorithm=request.algorithm,
        params={
            "ambulances_to_add": request.ambulances_to_add,
            "first_aid_nodes_to_add": request.first_aid_nodes_to_add,
            "hour_of_day": request.hour_of_day,
            "weather_condition": request.weather_condition
        },
        status="running"
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    # Run in background
    background_tasks.add_task(_run_optimization_task, run.id, request)

    return PlacementRunResponse.model_validate(run)


async def _run_optimization_task(run_id: UUID, request: PlacementRunRequest):
    """Background task for optimization"""
    from app.core.database import async_session_maker

    async with async_session_maker() as db:
        try:
            optimizer = PlacementOptimizer(db)
            result = await optimizer.optimize(
                corridor_id=request.corridor_id,
                ambulances_to_add=request.ambulances_to_add,
                first_aid_nodes_to_add=request.first_aid_nodes_to_add,
                hour_of_day=request.hour_of_day,
                weather_condition=request.weather_condition,
                algorithm=request.algorithm
            )

            # Update run with results
            run = await db.get(PlacementRun, run_id)
            if run:
                run.status = result["status"]
                run.coverage_before_pct = result.get("coverage_before_pct")
                run.coverage_after_pct = result.get("coverage_after_pct")
                run.km_covered_before = result.get("km_covered_before")
                run.km_covered_after = result.get("km_covered_after")
                run.proposed_ambulance_base_ids = [
                    UUID(p["at_cell_id"]) for p in result.get("proposed_ambulance_bases", [])
                ]
                run.proposed_first_aid_node_ids = [
                    UUID(p["at_cell_id"]) for p in result.get("proposed_first_aid_nodes", [])
                ]
                from datetime import datetime
                run.completed_at = datetime.utcnow()
                await db.commit()
        except Exception as e:
            run = await db.get(PlacementRun, run_id)
            if run:
                run.status = "failed"
                await db.commit()


@router.get("/{run_id}", response_model=PlacementRunResponse)
async def get_placement_run(run_id: UUID, db: AsyncSession = Depends(get_db)):
    run = await db.get(PlacementRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Placement run not found")
    return PlacementRunResponse.model_validate(run)


@router.get("", response_model=PlacementRunListResponse)
async def list_placement_runs(
    corridor_id: Optional[UUID] = None,
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    from sqlalchemy import func
    stmt = select(PlacementRun).order_by(PlacementRun.created_at.desc())
    if corridor_id:
        stmt = stmt.where(PlacementRun.corridor_id == corridor_id)
    stmt = stmt.limit(limit).offset(offset)

    result = await db.execute(stmt)
    runs = result.scalars().all()

    count_stmt = select(func.count()).select_from(PlacementRun)
    if corridor_id:
        count_stmt = count_stmt.where(PlacementRun.corridor_id == corridor_id)
    total = (await db.execute(count_stmt)).scalar() or 0

    return PlacementRunListResponse(
        placement_runs=[PlacementRunResponse.model_validate(r) for r in runs],
        total=total
    )