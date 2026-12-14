from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional

from app.core.database import get_db
from app.models.simulation_run import SimulationRun
from app.schemas.simulation import SimulationRunRequest, SimulationRunResponse, SimulationRunListResponse
from app.services.simulation_service import SimulationService

router = APIRouter()


@router.post("/run", response_model=SimulationRunResponse)
async def run_simulation(
    request: SimulationRunRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    run = SimulationRun(
        corridor_id=request.corridor_id,
        placement_run_id=request.placement_run_id,
        name=request.name,
        num_iterations=request.num_iterations,
        crash_rate_per_km_per_year=request.crash_rate_per_km_per_year,
        fatality_rate_without_trauma_care=request.fatality_rate_without_trauma_care,
        fatality_rate_with_trauma_care=request.fatality_rate_with_trauma_care,
        response_time_threshold_minutes=request.response_time_threshold_minutes,
        assumptions=request.assumptions,
        status="running"
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    background_tasks.add_task(_run_simulation_task, run.id, request)

    return SimulationRunResponse.model_validate(run)


async def _run_simulation_task(run_id: UUID, request: SimulationRunRequest):
    from app.core.database import async_session_maker

    async with async_session_maker() as db:
        try:
            service = SimulationService(db)
            result = await service.run_simulation(
                corridor_id=request.corridor_id,
                placement_run_id=request.placement_run_id,
                num_iterations=request.num_iterations,
                crash_rate_per_km_per_year=request.crash_rate_per_km_per_year,
                fatality_rate_without_care=request.fatality_rate_without_trauma_care,
                fatality_rate_with_care=request.fatality_rate_with_trauma_care,
                response_time_threshold_minutes=request.response_time_threshold_minutes
            )

            run = await db.get(SimulationRun, run_id)
            if run:
                run.status = result["status"]
                run.results = result.get("results")
                run.assumptions = result.get("assumptions")
                from datetime import datetime
                run.completed_at = datetime.utcnow()
                await db.commit()
        except Exception as e:
            run = await db.get(SimulationRun, run_id)
            if run:
                run.status = "failed"
                await db.commit()


@router.get("/{run_id}", response_model=SimulationRunResponse)
async def get_simulation_run(run_id: UUID, db: AsyncSession = Depends(get_db)):
    run = await db.get(SimulationRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Simulation run not found")
    return SimulationRunResponse.model_validate(run)


@router.get("", response_model=SimulationRunListResponse)
async def list_simulation_runs(
    corridor_id: Optional[UUID] = None,
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(SimulationRun).order_by(SimulationRun.created_at.desc())
    if corridor_id:
        stmt = stmt.where(SimulationRun.corridor_id == corridor_id)
    stmt = stmt.limit(limit).offset(offset)

    result = await db.execute(stmt)
    runs = result.scalars().all()

    count_stmt = select(func.count()).select_from(SimulationRun)
    if corridor_id:
        count_stmt = count_stmt.where(SimulationRun.corridor_id == corridor_id)
    total = (await db.execute(count_stmt)).scalar() or 0

    return SimulationRunListResponse(
        simulation_runs=[SimulationRunResponse.model_validate(r) for r in runs],
        total=total
    )