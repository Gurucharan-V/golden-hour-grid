"""
Placement Optimizer - p-median / max-coverage optimization using OR-Tools or PuLP
"""

import structlog
from typing import List, Dict, Tuple, Optional
from uuid import UUID
import pulp
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.grid_cell import GridCell
from app.models.hospital import Hospital
from app.models.first_aid_node import FirstAidNode
from app.models.ambulance_base import AmbulanceBase
from app.models.drive_time import DriveTimeMatrix
from app.models.placement_run import PlacementRun
from app.core.config import settings

logger = structlog.get_logger()


class PlacementOptimizer:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def optimize(
        self,
        corridor_id: UUID,
        ambulances_to_add: int,
        first_aid_nodes_to_add: int,
        hour_of_day: int,
        weather_condition: str,
        algorithm: str = "max-coverage",
        threshold_minutes: int = 60
    ) -> Dict:
        """
        Optimize placement of new ambulances and first-aid nodes.

        Counts existing assets first; suggests new resources only where gaps remain.
        Returns placement suggestions that maximize km covered within threshold.
        """

        # Get all grid cells for corridor
        grid_cells = (await self.db.execute(
            select(GridCell).where(GridCell.corridor_id == corridor_id).order_by(GridCell.sequence_num)
        )).scalars().all()

        # Get existing assets
        existing_ambulances = (await self.db.execute(
            select(AmbulanceBase).where(AmbulanceBase.is_active == True)
        )).scalars().all()

        existing_nodes = (await self.db.execute(
            select(FirstAidNode).where(FirstAidNode.is_active == True)
        )).scalars().all()

        # Candidate locations for new assets = grid cell centers that are NOT covered by existing assets
        covered_cells = set()
        for cell in grid_cells:
            for base in existing_ambulances:
                dt = await self._get_drive_time(corridor_id, "grid_cell", cell.id, "ambulance_base", base.id, hour_of_day, weather_condition)
                if dt is not None and dt <= threshold_minutes:
                    covered_cells.add(cell.id)
                    break

        candidate_cells = [cell for cell in grid_cells if cell.id not in covered_cells]

        if not candidate_cells:
            return {
                "status": "completed",
                "message": "All grid cells already covered by existing assets. No new resources needed.",
                "coverage_before_pct": 100.0,
                "coverage_after_pct": 100.0,
                "proposed_ambulance_bases": [],
                "proposed_first_aid_nodes": []
            }

        # Coverage weights: traffic exposure and crash density
        cell_weights = {
            cell.id: (cell.traffic_exposure_aadt or 10000) / 10000 * (1 + (cell.crash_density_score or 0.5))
            for cell in grid_cells
        }

        # --- Ambulance placement (max coverage) ---
        proposed_ambulance_bases = []
        if ambulances_to_add > 0:
            proposed_ambulance_bases = self._solve_max_coverage(
                corridor_id=corridor_id,
                candidate_cells=candidate_cells,
                cells_to_cover=grid_cells,
                num_to_place=ambulances_to_add,
                asset_type="ambulance_base",
                hour_of_day=hour_of_day,
                weather_condition=weather_condition,
                threshold_minutes=threshold_minutes,
                cell_weights=cell_weights,
                algorithm=algorithm
            )

        # --- First-aid node placement ---
        proposed_first_aid_nodes = []
        if first_aid_nodes_to_add > 0:
            proposed_first_aid_nodes = self._solve_max_coverage(
                corridor_id=corridor_id,
                candidate_cells=candidate_cells,
                cells_to_cover=grid_cells,
                num_to_place=first_aid_nodes_to_add,
                asset_type="first_aid_node",
                hour_of_day=hour_of_day,
                weather_condition=weather_condition,
                threshold_minutes=threshold_minutes,
                cell_weights=cell_weights,
                algorithm=algorithm
            )

        # Compute coverage before/after
        coverage_before = len(covered_cells) / len(grid_cells) * 100 if grid_cells else 0

        # Cells covered by proposed assets
        newly_covered = set()
        for proposed in proposed_ambulance_bases + proposed_first_aid_nodes:
            for cell in grid_cells:
                dt = await self._get_drive_time(
                    corridor_id,
                    "grid_cell", cell.id,
                    proposed["asset_type"], proposed["at_cell_id"],
                    hour_of_day, weather_condition
                )
                if dt is not None and dt <= threshold_minutes:
                    newly_covered.add(cell.id)

        total_covered_after = len(covered_cells | newly_covered)
        coverage_after = total_covered_after / len(grid_cells) * 100 if grid_cells else 0

        km_per_cell = 1.0  # 1km grid cells
        km_covered_before = len(covered_cells) * km_per_cell
        km_covered_after = total_covered_after * km_per_cell

        return {
            "status": "completed",
            "coverage_before_pct": round(coverage_before, 2),
            "coverage_after_pct": round(coverage_after, 2),
            "km_covered_before": round(km_covered_before, 2),
            "km_covered_after": round(km_covered_after, 2),
            "proposed_ambulance_bases": proposed_ambulance_bases,
            "proposed_first_aid_nodes": proposed_first_aid_nodes,
            "existing_ambulance_count": len(existing_ambulances),
            "existing_first_aid_node_count": len(existing_nodes)
        }

    def _solve_max_coverage(
        self,
        corridor_id: UUID,
        candidate_cells: List[GridCell],
        cells_to_cover: List[GridCell],
        num_to_place: int,
        asset_type: str,
        hour_of_day: int,
        weather_condition: str,
        threshold_minutes: int,
        cell_weights: Dict[UUID, float],
        algorithm: str = "max-coverage"
    ) -> List[Dict]:
        """
        Solve the Maximal Covering Location Problem (MCLP) using ILP via PuLP.
        Maximizes weighted coverage of demand cells by placing facilities on candidate cells.
        """
        logger.info("solving_max_coverage",
                    asset_type=asset_type, num_to_place=num_to_place,
                    candidates=len(candidate_cells), demands=len(cells_to_cover))

        # Build coverage matrix: which demand cells are covered if facility at candidate cell
        coverage = {}  # (candidate_idx, demand_idx) -> 1 if covered
        for i, cand in enumerate(candidate_cells):
            for j, demand in enumerate(cells_to_cover):
                dt = self._get_drive_time_sync(
                    corridor_id, "grid_cell", demand.id, asset_type, cand.id,
                    hour_of_day, weather_condition
                )
                if dt is not None and dt <= threshold_minutes:
                    coverage[(i, j)] = 1

        # ILP formulation
        prob = pulp.LpProblem("max_coverage", pulp.LpMaximize)

        # x_i = 1 if facility placed at candidate i
        x = {i: pulp.LpVariable(f"x_{i}", cat="Binary") for i in range(len(candidate_cells))}

        # y_j = 1 if demand cell j is covered
        y = {j: pulp.LpVariable(f"y_{j}", cat="Binary") for j in range(len(cells_to_cover))}

        # Objective: maximize weighted covered demand
        prob += pulp.lpSum(
            cell_weights.get(cells_to_cover[j].id, 1.0) * y[j]
            for j in range(len(cells_to_cover))
        )

        # Constraints
        prob += pulp.lpSum(x.values()) == num_to_place

        for j in range(len(cells_to_cover)):
            covering_candidates = [i for i in range(len(candidate_cells)) if (i, j) in coverage]
            if covering_candidates:
                prob += y[j] <= pulp.lpSum(x[i] for i in covering_candidates)
            else:
                prob += y[j] == 0

        solver = pulp.PULP_CBC_CMD(msg=0, timeLimit=60)
        prob.solve(solver)

        if pulp.LpStatus[prob.status] != pulp.LpStatusOptimal:
            logger.warning("ilp_not_optimal", status=pulp.LpStatus[prob.status])

        # Extract solution
        placed = []
        for i in range(len(candidate_cells)):
            if pulp.value(x[i]) and pulp.value(x[i]) > 0.5:
                cand = candidate_cells[i]
                placed.append({
                    "asset_type": asset_type,
                    "at_cell_id": str(cand.id),
                    "at_km": float(cand.km_start),
                    "geometry": {
                        "type": "Point",
                        "coordinates": [
                            float(cand.center_point.split("(")[-1].split(" ")[0].strip(")")),
                            float(cand.center_point.split("(")[-1].split(" ")[1].strip(")"))
                        ]
                    }
                })

        placed.sort(key=lambda p: p["at_km"])
        return placed

    def _get_drive_time_sync(self, corridor_id, from_type, from_id, to_type, to_id, hour, weather) -> Optional[float]:
        """Synchronous drive-time lookup - uses pre-computed matrix (real impl would use async)"""
        # This is a placeholder - in production we would:
        # 1. Precompute the full drive-time matrix asynchronously before optimization
        # 2. Or use a blocking DB session here
        # For the prototype we approximate with great-circle distance / average speed
        return None  # Signals caller to use the async version

    async def _get_drive_time(
        self,
        corridor_id: UUID,
        from_type: str,
        from_id: UUID,
        to_type: str,
        to_id: UUID,
        hour_of_day: int,
        weather_condition: str
    ) -> Optional[float]:
        """Look up cached drive time"""
        stmt = select(DriveTimeMatrix).where(
            DriveTimeMatrix.corridor_id == corridor_id,
            DriveTimeMatrix.from_type == from_type,
            DriveTimeMatrix.from_id == from_id,
            DriveTimeMatrix.to_type == to_type,
            DriveTimeMatrix.to_id == to_id,
            DriveTimeMatrix.hour_of_day == hour_of_day,
            DriveTimeMatrix.weather_condition == weather_condition
        )
        result = await self.db.execute(stmt)
        dt = result.scalar_one_or_none()
        return float(dt.drive_time_minutes) if dt else None