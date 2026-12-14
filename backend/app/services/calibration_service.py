"""
Calibration Service - compares estimated vs actual response times and updates the Grid
"""

import structlog
from typing import Dict, List, Optional
from uuid import UUID
from collections import defaultdict
import numpy as np
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.scan_log import ScanLog
from app.models.calibration import CalibrationPoint
from app.models.grid_cell import GridCell
from app.models.drive_time import DriveTimeMatrix

logger = structlog.get_logger()


class CalibrationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def run_calibration(self, corridor_id: UUID) -> Dict:
        """
        Compare estimated vs actual response times from scan logs.
        Produces calibration points and flags persistently slow stretches.
        """
        # Get scan logs with actual arrival times
        stmt = select(ScanLog).where(
            ScanLog.corridor_id == corridor_id,
            ScanLog.actual_hospital_arrival_minutes != None
        ).order_by(ScanLog.scan_timestamp.desc()).limit(1000)

        result = await self.db.execute(stmt)
        scan_logs = result.scalars().all()

        if not scan_logs:
            return {
                "corridor_id": corridor_id,
                "total_points": 0,
                "avg_error_minutes": 0.0,
                "max_error_minutes": 0.0,
                "by_hour": {},
                "by_weather": {},
                "by_route_type": {},
                "flagged_stretches": [],
                "message": "No scan logs with actual arrival times yet."
            }

        # Group by route, hour, weather
        groups = defaultdict(list)
        for log in scan_logs:
            if log.recommended_hospital_id is None:
                continue
            key = (
                log.recommended_hospital_id,
                log.scan_timestamp.hour,
                "clear"  # weather not tracked per-scan in prototype
            )
            groups[key].append({
                "estimated": float(log.estimated_hospital_arrival_minutes or 0),
                "actual": float(log.actual_hospital_arrival_minutes),
                "location": log.location,
                "channel": log.channel
            })

        # Create calibration points
        calibration_points = []
        for (hospital_id, hour, weather), samples in groups.items():
            estimated_avg = np.mean([s["estimated"] for s in samples])
            actual_avg = np.mean([s["actual"] for s in samples])
            error = actual_avg - estimated_avg

            cal_point = CalibrationPoint(
                corridor_id=corridor_id,
                from_type="scan",
                from_id=hospital_id,  # simplified - real impl would group by origin cell
                to_type="hospital",
                to_id=hospital_id,
                hour_of_day=hour,
                weather_condition=weather,
                estimated_minutes=estimated_avg,
                actual_minutes=actual_avg,
                sample_count=len(samples),
                source="scan_log"
            )
            self.db.add(cal_point)
            calibration_points.append({
                "hospital_id": str(hospital_id),
                "hour": hour,
                "weather": weather,
                "estimated": estimated_avg,
                "actual": actual_avg,
                "error": error,
                "sample_count": len(samples)
            })

        await self.db.commit()

        # Summary statistics
        all_estimated = [p["estimated"] for p in calibration_points]
        all_actual = [p["actual"] for p in calibration_points]
        all_errors = [p["error"] for p in calibration_points]

        by_hour = defaultdict(list)
        for p in calibration_points:
            by_hour[p["hour"]].append(p["error"])

        # Flag stretches where actual >> estimated consistently (>=5 min over, >=3 samples)
        flagged = [
            p for p in calibration_points
            if p["error"] >= 5.0 and p["sample_count"] >= 3
        ]

        return {
            "total_points": len(calibration_points),
            "avg_error_minutes": float(np.mean(all_errors)) if all_errors else 0,
            "max_error_minutes": float(np.max(all_errors)) if all_errors else 0,
            "bias_direction": "underestimate" if np.mean(all_errors) > 0 else "overestimate",
            "by_hour": {str(h): float(np.mean(errs)) for h, errs in by_hour.items()},
            "flagged_stretches": flagged,
            "points": calibration_points[:50]  # limit for display
        }