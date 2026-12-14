"""
Routing Service - Interface to OSRM for drive-time calculations
"""

import math
import httpx
import structlog
from typing import List, Tuple, Optional, Dict, Any
from shapely.geometry import Point, LineString, mapping
from app.core.config import settings

logger = structlog.get_logger()


class RoutingService:
    def __init__(self):
        self.osrm_url = settings.OSRM_URL
        self.client = httpx.AsyncClient(timeout=2.0)
        self._osrm_available = True

    async def close(self):
        await self.client.aclose()

    async def get_route(
        self,
        start_lon: float,
        start_lat: float,
        end_lon: float,
        end_lat: float,
        profile: str = "driving"
    ) -> Optional[Dict[str, Any]]:
        """Get route between two points"""
        if not self._osrm_available:
            return self._haversine_route_fallback(start_lon, start_lat, end_lon, end_lat)

        url = f"{self.osrm_url}/route/v1/{profile}/{start_lon},{start_lat};{end_lon},{end_lat}"
        params = {
            "overview": "full",
            "geometries": "geojson",
            "steps": "false"
        }

        try:
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            if data["code"] != "Ok" or not data["routes"]:
                return None

            route = data["routes"][0]
            return {
                "distance_km": route["distance"] / 1000,
                "duration_minutes": route["duration"] / 60,
                "geometry": route["geometry"]
            }
        except Exception as e:
            self._osrm_available = False
            logger.warning("osrm_route_failed_using_haversine_fallback", error=str(e), start=(start_lon, start_lat), end=(end_lon, end_lat))
            return self._haversine_route_fallback(start_lon, start_lat, end_lon, end_lat)

    def _haversine_route_fallback(
        self,
        start_lon: float,
        start_lat: float,
        end_lon: float,
        end_lat: float,
    ) -> Dict[str, Any]:
        """Estimate road distance and drive time when OSRM is unavailable."""
        r = 6371.0
        lat1, lon1, lat2, lon2 = map(math.radians, [start_lat, start_lon, end_lat, end_lon])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        straight_km = 2 * r * math.asin(math.sqrt(a))
        road_km = straight_km * 1.25
        duration_minutes = (road_km / 55.0) * 60.0
        return {
            "distance_km": round(road_km, 2),
            "duration_minutes": round(duration_minutes, 1),
            "geometry": {
                "type": "LineString",
                "coordinates": [[start_lon, start_lat], [end_lon, end_lat]],
            },
        }

    async def get_drive_time_matrix(
        self,
        sources: List[Tuple[float, float]],  # (lon, lat)
        destinations: List[Tuple[float, float]],
        profile: str = "driving"
    ) -> List[List[Optional[float]]]:
        """Get drive-time matrix between sources and destinations"""
        if not sources or not destinations:
            return []

        coords = ";".join([f"{lon},{lat}" for lon, lat in sources + destinations])
        url = f"{self.osrm_url}/table/v1/{profile}/{coords}"
        params = {
            "sources": ";".join(str(i) for i in range(len(sources))),
            "destinations": ";".join(str(len(sources) + i) for i in range(len(destinations))),
            "annotations": "duration,distance"
        }

        try:
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            if data["code"] != "Ok":
                return [[None] * len(destinations) for _ in sources]

            durations = data.get("durations", [])
            return [[
                durations[i][j] / 60 if durations[i][j] is not None else None
                for j in range(len(destinations))
            ] for i in range(len(sources))]
        except Exception as e:
            logger.error("osrm_matrix_failed", error=str(e))
            return [[None] * len(destinations) for _ in sources]

    async def get_nearest_point(self, lon: float, lat: float) -> Optional[Tuple[float, float]]:
        """Snap point to nearest road"""
        url = f"{self.osrm_url}/nearest/v1/driving/{lon},{lat}"
        params = {"number": 1}

        try:
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            if data["code"] == "Ok" and data["waypoints"]:
                wp = data["waypoints"][0]
                return (wp["location"][0], wp["location"][1])
            return None
        except Exception as e:
            logger.error("osrm_nearest_failed", error=str(e))
            return None

    def apply_speed_profile(
        self,
        base_duration_minutes: float,
        hour_of_day: int,
        weather_condition: str
    ) -> float:
        """Apply hour-of-day and weather speed adjustments"""
        # Hour-of-day multipliers (peak hours slower)
        hour_multipliers = {
            0: 0.85, 1: 0.85, 2: 0.85, 3: 0.85, 4: 0.85, 5: 0.9,
            6: 1.0, 7: 1.2, 8: 1.3, 9: 1.2, 10: 1.1,
            11: 1.1, 12: 1.1, 13: 1.1, 14: 1.1,
            15: 1.1, 16: 1.2, 17: 1.3, 18: 1.3,
            19: 1.2, 20: 1.1, 21: 1.0, 22: 0.95, 23: 0.9
        }

        weather_multipliers = {
            "clear": 1.0,
            "monsoon": 1.4,
            "fog": 1.3,
            "festival": 1.5
        }

        hour_mult = hour_multipliers.get(hour_of_day, 1.0)
        weather_mult = weather_multipliers.get(weather_condition, 1.0)

        return base_duration_minutes * hour_mult * weather_mult