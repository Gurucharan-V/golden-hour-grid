"""
Simulation Service - Monte Carlo lives-saved simulator
"""

import structlog
import numpy as np
from typing import Dict, List, Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.grid_cell import GridCell
from app.models.ambulance_base import AmbulanceBase
from app.models.drive_time import DriveTimeMatrix
from app.models.simulation_run import SimulationRun
from app.core.config import settings

logger = structlog.get_logger()


class SimulationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def run_simulation(
        self,
        corridor_id: UUID,
        placement_run_id: Optional[UUID],
        num_iterations: int,
        crash_rate_per_km_per_year: float,
        fatality_rate_without_care: float,
        fatality_rate_with_care: float,
        response_time_threshold_minutes: int,
        hour_of_day: int = 14,
        weather_condition: str = "clear",
        assumptions: Optional[Dict] = None
    ) -> Dict:
        """
        Monte Carlo simulation of crash events along the corridor.

        For each iteration:
        - Sample crash locations (Poisson process along corridor length)
        - For each crash, look up response time (drive time from nearest ambulance to crash)
        - Apply fatality model: if response time <= threshold, reduced fatality rate
        - Compare with and without proposed placement
        - Report estimated lives saved

        All assumptions are recorded and must be displayed on screen.
        """

        grid_cells = (await self.db.execute(
            select(GridCell)
            .where(GridCell.corridor_id == corridor_id)
            .order_by(GridCell.sequence_num)
        )).scalars().all()

        if not grid_cells:
            return {"error": "No grid cells found for corridor"}

        # Get proposed placements if a placement run is specified
        proposed_bases = []
        if placement_run_id:
            run = await self.db.get(PlacementRun, placement_run_id)
            if run and run.proposed_ambulance_base_ids:
                proposed_bases = [
                    await self.db.get(AmbulanceBase, aid)
                    for aid in run.proposed_ambulance_base_ids
                ]

        # Collect existing ambulance bases
        existing_bases = (await self.db.execute(
            select(AmbulanceBase).where(AmbulanceBase.is_active == True)
        )).scalars().all()

        all_bases = existing_bases + [b for b in proposed_bases if b]

        # For each grid cell, compute response time to nearest base
        cell_response_times_existing = {}
        cell_response_times_with_proposed = {}

        for cell in grid_cells:
            cell_id = cell.id
            cell_response_times_existing[cell_id] = await self._get_min_response_time(
                corridor_id, cell_id, "ambulance_base", existing_bases, hour_of_day, weather_condition
            )
            cell_response_times_with_proposed[cell_id] = await self._get_min_response_time(
                corridor_id, cell_id, "ambulance_base", all_bases, hour_of_day, weather_condition
            )

        # Convert to arrays for fast simulation
        cell_ids = [cell.id for cell in grid_cells]
        cell_weights = np.array([
            (cell.traffic_exposure_aadt or 10000) / 10000.0
            for cell in grid_cells
        ])
        cell_weights = cell_weights / cell_weights.sum()  # normalize

        rt_existing = np.array([
            cell_response_times_existing[cid] if cell_response_times_existing[cid] is not None else 999.0
            for cid in cell_ids
        ])
        rt_proposed = np.array([
            cell_response_times_with_proposed[cid] if cell_response_times_with_proposed[cid] is not None else 999.0
            for cid in cell_ids
        ])

        corridor_length_km = float(grid_cells[-1].km_end)

        # Run Monte Carlo
        rng = np.random.default_rng(42)
        deaths_existing_list = []
        deaths_proposed_list = []

        for _ in range(num_iterations):
            # Sample number of crashes (Poisson)
            num_crashes = rng.poisson(corridor_length_km * crash_rate_per_km_per_year)

            if num_crashes == 0:
                deaths_existing_list.append(0)
                deaths_proposed_list.append(0)
                continue

            # Sample crash locations (weighted by traffic)
            crash_cells = rng.choice(len(cell_ids), size=num_crashes, p=cell_weights)

            # For each crash, determine fatality
            response_times_existing = rt_existing[crash_cells]
            response_times_proposed = rt_proposed[crash_cells]

            # Fatality model: if within threshold, use fatality_rate_with_care; else fatality_rate_without_care
            deaths_existing = np.sum(
                rng.random(num_crashes) < np.where(
                    response_times_existing <= response_time_threshold_minutes,
                    fatality_rate_with_care,
                    fatality_rate_without_care
                )
            )
            deaths_proposed = np.sum(
                rng.random(num_crashes) < np.where(
                    response_times_proposed <= response_time_threshold_minutes,
                    fatality_rate_with_care,
                    fatality_rate_without_care
                )
            )

            deaths_existing_list.append(deaths_existing)
            deaths_proposed_list.append(deaths_proposed)

        deaths_existing = np.array(deaths_existing_list)
        deaths_proposed = np.array(deaths_proposed_list)
        lives_saved = deaths_existing - deaths_proposed

        results = {
            "num_iterations": num_iterations,
            "corridor_length_km": corridor_length_km,
            "crashes_per_year_mean": float(np.mean(num_crashes)) if num_crashes else 0,
            "deaths_existing_mean": float(np.mean(deaths_existing)),
            "deaths_existing_ci95": [float(np.percentile(deaths_existing, 2.5)), float(np.percentile(deaths_existing, 97.5))],
            "deaths_proposed_mean": float(np.mean(deaths_proposed)),
            "deaths_proposed_ci95": [float(np.percentile(deaths_proposed, 2.5)), float(np.percentile(deaths_proposed, 97.5))],
            "lives_saved_mean": float(np.mean(lives_saved)),
            "lives_saved_ci95": [float(np.percentile(lives_saved, 2.5)), float(np.percentile(lives_saved, 97.5))],
            "pct_improvement": float((np.mean(lives_saved) / max(np.mean(deaths_existing), 1e-6)) * 100)
        }

        all_assumptions = {
            "crash_rate_per_km_per_year": crash_rate_per_km_per_year,
            "fatality_rate_without_trauma_care": fatality_rate_without_care,
            "fatality_rate_with_trauma_care_within_threshold": fatality_rate_with_care,
            "response_time_threshold_minutes": response_time_threshold_minutes,
            "crash_locations_weighted_by_traffic_exposure": True,
            "crash_count_follows_poisson_distribution": True,
            "response_times_from_static_drive_time_matrix": True,
            "no_seasonal_or_day_of_week_variation": True,
            "ambulance_availability_ignored_in_model": True,
            "custom": assumptions or {}
        }

        return {
            "results": results,
            "assumptions": all_assumptions,
            "status": "completed"
        }

    async def _get_min_response_time(
        self,
        corridor_id: UUID,
        grid_cell_id: UUID,
        to_type: str,
        bases: List[AmbulanceBase],
        hour_of_day: int,
        weather_condition: str
    ) -> Optional[float]:
        """Get minimum response time from any base to the grid cell"""
        min_rt = None
        for base in bases:
            stmt = select(DriveTimeMatrix).where(
                DriveTimeMatrix.corridor_id == corridor_id,
                DriveTimeMatrix.from_type == "grid_cell",
                DriveTimeMatrix.from_id == grid_cell_id,
                DriveTimeMatrix.to_type == to_type,
                DriveTimeMatrix.to_id == base.id,
                DriveTimeMatrix.hour_of_day == hour_of_day,
                DriveTimeMatrix.weather_condition == weather_condition
            )
            result = await self.db.execute(stmt)
            dt = result.scalar_one_or_none()
            if dt:
                rt = float(dt.drive_time_minutes)
                if min_rt is None or rt < min_rt:
                    min_rt = rt
        return min_rt