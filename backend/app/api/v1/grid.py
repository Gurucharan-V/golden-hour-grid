from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import List, Optional

from app.core.database import get_db
from app.models.grid_cell import GridCell
from app.models.corridor import Corridor
from app.schemas.grid_cell import GridCellResponse, GridCellListResponse, CoverageStats
from app.services.routing_service import RoutingService

router = APIRouter()


@router.get("/{corridor_id}/cells", response_model=GridCellListResponse)
async def get_grid_cells(
    corridor_id: UUID,
    limit: int = Query(1000, le=5000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    # Verify corridor exists
    corridor = await db.get(Corridor, corridor_id)
    if not corridor:
        raise HTTPException(status_code=404, detail="Corridor not found")

    stmt = (
        select(GridCell)
        .where(GridCell.corridor_id == corridor_id)
        .order_by(GridCell.sequence_num)
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    cells = result.scalars().all()

    # Count total
    count_stmt = select(func.count()).select_from(GridCell).where(GridCell.corridor_id == corridor_id)
    total = (await db.execute(count_stmt)).scalar() or 0

    return GridCellListResponse(
        grid_cells=[GridCellResponse.model_validate(c) for c in cells],
        total=total
    )


@router.get("/{corridor_id}/coverage", response_model=CoverageStats)
async def get_coverage_stats(
    corridor_id: UUID,
    hour_of_day: int = Query(14, ge=0, le=23),
    weather_condition: str = Query("clear"),
    db: AsyncSession = Depends(get_db)
):
    corridor = await db.get(Corridor, corridor_id)
    if not corridor:
        raise HTTPException(status_code=404, detail="Corridor not found")

    stmt = select(GridCell).where(GridCell.corridor_id == corridor_id)
    result = await db.execute(stmt)
    cells = result.scalars().all()

    if not cells:
        return CoverageStats(
            total_km=0, covered_30min_km=0, covered_30min_pct=0,
            covered_60min_km=0, covered_60min_pct=0,
            trauma_desert_km=0, trauma_desert_pct=0,
            by_hour={}, by_weather={}
        )

    total_km = sum(float(c.km_end - c.km_start) for c in cells)
    covered_30min_km = sum(
        float(c.km_end - c.km_start) for c in cells if c.drive_time_30min
    )
    covered_60min_km = sum(
        float(c.km_end - c.km_start) for c in cells if c.drive_time_60min
    )
    trauma_desert_km = total_km - covered_60min_km

    return CoverageStats(
        total_km=round(total_km, 2),
        covered_30min_km=round(covered_30min_km, 2),
        covered_30min_pct=round(covered_30min_km / total_km * 100, 1) if total_km > 0 else 0,
        covered_60min_km=round(covered_60min_km, 2),
        covered_60min_pct=round(covered_60min_km / total_km * 100, 1) if total_km > 0 else 0,
        trauma_desert_km=round(trauma_desert_km, 2),
        trauma_desert_pct=round(trauma_desert_km / total_km * 100, 1) if total_km > 0 else 0,
        by_hour={},  # would need precomputed stats per hour
        by_weather={}  # would need precomputed stats per weather
    )


@router.get("/{corridor_id}/trauma-deserts")
async def get_trauma_deserts(
    corridor_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get ranked trauma desert stretches (>60 min to trauma hospital)"""
    corridor = await db.get(Corridor, corridor_id)
    if not corridor:
        raise HTTPException(status_code=404, detail="Corridor not found")

    stmt = (
        select(GridCell)
        .where(
            GridCell.corridor_id == corridor_id,
            GridCell.drive_time_60min == False
        )
        .order_by(GridCell.priority_score.desc().nullslast())
    )
    result = await db.execute(stmt)
    cells = result.scalars().all()

    # Group contiguous cells into stretches
    stretches = []
    current_stretch = None

    for cell in cells:
        if current_stretch and float(cell.km_start) == float(current_stretch["km_end"]):
            # Extend current stretch
            current_stretch["km_end"] = float(cell.km_end)
            current_stretch["cells"].append(GridCellResponse.model_validate(cell))
            current_stretch["priority_score"] = max(
                current_stretch.get("priority_score", 0),
                float(cell.priority_score or 0)
            )
        else:
            # Start new stretch
            if current_stretch:
                stretches.append(current_stretch)
            current_stretch = {
                "km_start": float(cell.km_start),
                "km_end": float(cell.km_end),
                "length_km": float(cell.km_end - cell.km_start),
                "priority_score": float(cell.priority_score or 0),
                "cells": [GridCellResponse.model_validate(cell)],
                "traffic_exposure_aadt": cell.traffic_exposure_aadt,
                "crash_density_score": float(cell.crash_density_score or 0),
                "mobile_coverage_quality": cell.mobile_coverage_quality
            }

    if current_stretch:
        stretches.append(current_stretch)

    # Sort by priority score
    stretches.sort(key=lambda s: s["priority_score"], reverse=True)

    return {"stretches": stretches, "total_desert_km": sum(s["length_km"] for s in stretches)}