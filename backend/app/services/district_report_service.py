"""
District Report Service - generates shareable public scorecards per district
"""

import structlog
from typing import Dict, List
from uuid import UUID
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.corridor import Corridor
from app.models.grid_cell import GridCell
from app.models.district_report import DistrictReportCard

logger = structlog.get_logger()


class DistrictReportService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_report_cards(self, corridor_id: UUID) -> List[Dict]:
        """Generate district-level report cards showing trauma desert km"""

        grid_cells = (await self.db.execute(
            select(GridCell).where(GridCell.corridor_id == corridor_id).order_by(GridCell.sequence_num)
        )).scalars().all()

        if not grid_cells:
            return []

        # Replace any previously generated cards for this corridor
        await self.db.execute(
            delete(DistrictReportCard).where(DistrictReportCard.corridor_id == corridor_id)
        )

        # For the prototype, we'll assign districts based on km ranges
        # In production, this would use actual district boundary polygons
        districts = [
            {"name": "Chennai", "km_start": 0, "km_end": 40},
            {"name": "Kanchipuram", "km_start": 40, "km_end": 85},
            {"name": "Chengalpattu", "km_start": 85, "km_end": 130},
            {"name": "Villupuram", "km_start": 130, "km_end": 200},
            {"name": "Cuddalore", "km_start": 200, "km_end": 250},
            {"name": "Thanjavur", "km_start": 250, "km_end": 300},
            {"name": "Tiruchirappalli", "km_start": 300, "km_end": 330},
        ]

        reports = []

        for district in districts:
            # Filter cells in this district
            district_cells = [
                c for c in grid_cells
                if float(c.km_start) >= district["km_start"] and float(c.km_end) <= district["km_end"]
            ]

            if not district_cells:
                continue

            total_km = sum(float(c.km_end) - float(c.km_start) for c in district_cells)
            desert_km = sum(
                float(c.km_end) - float(c.km_start)
                for c in district_cells
                if not c.drive_time_60min
            )
            desert_pct = (desert_km / total_km * 100) if total_km > 0 else 0

            # Weighted crash density
            weighted_crash = sum(
                float(c.crash_density_score or 0) * (float(c.km_end) - float(c.km_start))
                for c in district_cells
            ) / total_km if total_km > 0 else 0

            coverage_60min = sum(
                1 for c in district_cells if c.drive_time_60min
            ) / len(district_cells) * 100

            # Grade assignment
            if desert_pct <= 10:
                grade = "A"
            elif desert_pct <= 25:
                grade = "B"
            elif desert_pct <= 40:
                grade = "C"
            elif desert_pct <= 60:
                grade = "D"
            else:
                grade = "F"

            report = DistrictReportCard(
                corridor_id=corridor_id,
                district_name=district["name"],
                state="Tamil Nadu",
                total_corridor_km=total_km,
                trauma_desert_km=desert_km,
                trauma_desert_pct=desert_pct,
                population_exposed=0,  # would need population data
                crash_density_weighted=weighted_crash,
                coverage_60min_pct=coverage_60min,
                grade=grade
            )
            self.db.add(report)
            await self.db.flush()
            await self.db.refresh(report)
            reports.append(report)

        await self.db.commit()
        return reports

    async def get_report_cards(self, corridor_id: UUID) -> List[DistrictReportCard]:
        """Get existing report cards"""
        result = await self.db.execute(
            select(DistrictReportCard).where(DistrictReportCard.corridor_id == corridor_id)
        )
        return list(result.scalars().all())