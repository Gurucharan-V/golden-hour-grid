"""
Dispatch Service - Core service for emergency dispatch across all channels
Scores hospitals by trauma capability, drive time, and availability
"""

import structlog
from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2.functions import ST_Distance, ST_AsGeoJSON
from geoalchemy2.shape import to_shape
from shapely.geometry import Point, mapping

from app.models.hospital import Hospital
from app.models.first_aid_node import FirstAidNode
from app.models.ambulance_base import AmbulanceBase
from app.models.grid_cell import GridCell
from app.models.drive_time import DriveTimeMatrix
from app.models.scan_log import ScanLog
from app.services.routing_service import RoutingService
from app.core.config import settings
from app.schemas.dispatch import DispatchResponse, HospitalRecommendation, FirstAidNodeRecommendation

logger = structlog.get_logger()


class DispatchService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.routing = RoutingService()

    async def dispatch(
        self,
        corridor_id: UUID,
        latitude: float,
        longitude: float,
        language: str = "en",
        location_accuracy_meters: Optional[int] = None,
        location_source: str = "gps",
        channel: str = "qr",
        caller_phone_hash: Optional[str] = None
    ) -> DispatchResponse:
        """Main dispatch logic - finds best hospital and first aid node"""

        # Create scan log entry
        scan_log = ScanLog(
            corridor_id=corridor_id,
            channel=channel,
            location=func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326),
            location_accuracy_meters=location_accuracy_meters,
            location_source=location_source,
            language=language,
            caller_phone_hash=caller_phone_hash
        )
        self.db.add(scan_log)
        await self.db.flush()

        # Find nearest grid cell for drive-time estimates
        grid_cell = await self._find_nearest_grid_cell(corridor_id, longitude, latitude)

        # Get trauma-capable hospitals sorted by drive time
        hospitals = await self._get_trauma_hospitals_with_drive_time(
            corridor_id, grid_cell, longitude, latitude
        )

        # Get first aid nodes sorted by drive time
        first_aid_nodes = await self._get_first_aid_nodes_with_drive_time(
            corridor_id, grid_cell, longitude, latitude
        )

        # Get nearest ambulance base for ETA
        ambulance_eta = await self._get_ambulance_eta(corridor_id, longitude, latitude)

        # Select best hospital (trauma-capable preferred, then closest)
        recommended_hospital = hospitals[0] if hospitals else None
        recommended_node = first_aid_nodes[0] if first_aid_nodes else None

        # Calculate hospital arrival time
        hospital_arrival = ambulance_eta
        if recommended_hospital:
            hospital_arrival += recommended_hospital["drive_time_minutes"]

        # Update scan log with recommendations
        if recommended_hospital:
            scan_log.recommended_hospital_id = recommended_hospital["id"]
            scan_log.estimated_ambulance_arrival_minutes = ambulance_eta
            scan_log.estimated_hospital_arrival_minutes = hospital_arrival

        if recommended_node:
            scan_log.recommended_first_aid_node_id = recommended_node["id"]

        await self.db.commit()

        # Build response
        return DispatchResponse(
            scan_id=scan_log.id,
            timestamp=scan_log.scan_timestamp,
            location={"type": "Point", "coordinates": [longitude, latitude]},
            recommended_hospital=HospitalRecommendation(**recommended_hospital) if recommended_hospital else None,
            recommended_first_aid_node=FirstAidNodeRecommendation(**recommended_node) if recommended_node else None,
            estimated_ambulance_arrival_minutes=ambulance_eta,
            estimated_hospital_arrival_minutes=hospital_arrival,
            emergency_numbers={"108": settings.EMERGENCY_NUMBER_108, "112": settings.EMERGENCY_NUMBER_112},
            first_aid_steps=self._get_first_aid_steps(language),
            good_samaritan_note=self._get_good_samaritan_note(language),
            cashless_scheme_note=self._get_cashless_scheme_note(language),
            offline_mode=False
        )

    async def _find_nearest_grid_cell(
        self, corridor_id: UUID, lon: float, lat: float
    ) -> Optional[GridCell]:
        """Find the grid cell closest to the given point"""
        point = func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326)
        stmt = (
            select(GridCell)
            .where(GridCell.corridor_id == corridor_id)
            .order_by(GridCell.center_point.op("<->")(point))
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def _get_trauma_hospitals_with_drive_time(
        self,
        corridor_id: UUID,
        grid_cell: Optional[GridCell],
        lon: float,
        lat: float
    ) -> List[dict]:
        """Get trauma-capable hospitals with drive times from location"""
        # First try to get from cached drive-time matrix
        if grid_cell:
            stmt = (
                select(DriveTimeMatrix, Hospital)
                .join(Hospital, DriveTimeMatrix.to_id == Hospital.id)
                .where(
                    DriveTimeMatrix.corridor_id == corridor_id,
                    DriveTimeMatrix.from_type == "grid_cell",
                    DriveTimeMatrix.from_id == grid_cell.id,
                    DriveTimeMatrix.to_type == "hospital",
                    Hospital.trauma_capable == True
                )
                .order_by(DriveTimeMatrix.drive_time_minutes)
            )
            result = await self.db.execute(stmt)
            rows = result.all()
            if rows:
                return [
                    {
                        "id": hospital.id,
                        "hospital_id": hospital.id,
                        "name": hospital.name,
                        "address": hospital.address,
                        "phone": hospital.phone,
                        "trauma_level": hospital.trauma_level,
                        "trauma_capable": hospital.trauma_capable,
                        "drive_time_minutes": float(dt.drive_time_minutes),
                        "distance_km": float(dt.distance_km) if dt.distance_km else 0,
                        "geometry": {"type": "Point", "coordinates": [float(to_shape(hospital.geometry).x), float(to_shape(hospital.geometry).y)]},
                        "has_blood_bank": hospital.blood_bank,
                        "has_ct_scan": hospital.ct_scan,
                        "has_orthopedic_24x7": hospital.orthopedic_surgeon_24x7,
                        "has_neurosurgeon_24x7": hospital.neurosurgeon_24x7,
                        "has_anesthesiologist_24x7": hospital.anesthesiologist_24x7,
                        "pre_alert_sent": False
                    }
                    for dt, hospital in rows
                ]

        # Fallback: direct routing
        stmt = select(Hospital).where(
            Hospital.trauma_capable == True
        )
        result = await self.db.execute(stmt)
        hospitals = result.scalars().all()

        hospital_list = []
        for hospital in hospitals:
            geom = to_shape(hospital.geometry)
            route = await self.routing.get_route(lon, lat, geom.x, geom.y)
            if route:
                hospital_list.append({
                    "id": hospital.id,
                    "hospital_id": hospital.id,
                    "name": hospital.name,
                    "address": hospital.address,
                    "phone": hospital.phone,
                    "trauma_level": hospital.trauma_level,
                    "trauma_capable": hospital.trauma_capable,
                    "drive_time_minutes": route["duration_minutes"],
                    "distance_km": route["distance_km"],
                    "geometry": {"type": "Point", "coordinates": [geom.x, geom.y]},
                    "has_blood_bank": hospital.blood_bank,
                    "has_ct_scan": hospital.ct_scan,
                    "has_orthopedic_24x7": hospital.orthopedic_surgeon_24x7,
                    "has_neurosurgeon_24x7": hospital.neurosurgeon_24x7,
                    "has_anesthesiologist_24x7": hospital.anesthesiologist_24x7,
                    "pre_alert_sent": False
                })

        hospital_list.sort(key=lambda x: x["drive_time_minutes"])
        return hospital_list

    async def _get_first_aid_nodes_with_drive_time(
        self,
        corridor_id: UUID,
        grid_cell: Optional[GridCell],
        lon: float,
        lat: float
    ) -> List[dict]:
        """Get first aid nodes with drive times from location"""
        if grid_cell:
            stmt = (
                select(DriveTimeMatrix, FirstAidNode)
                .join(FirstAidNode, DriveTimeMatrix.to_id == FirstAidNode.id)
                .where(
                    DriveTimeMatrix.corridor_id == corridor_id,
                    DriveTimeMatrix.from_type == "grid_cell",
                    DriveTimeMatrix.from_id == grid_cell.id,
                    DriveTimeMatrix.to_type == "first_aid_node",
                    FirstAidNode.is_active == True
                )
                .order_by(DriveTimeMatrix.drive_time_minutes)
            )
            result = await self.db.execute(stmt)
            rows = result.all()
            if rows:
                return [
                    {
                        "id": node.id,
                        "node_id": node.id,
                        "name": node.name,
                        "node_type": node.node_type,
                        "address": node.address,
                        "phone": node.phone,
                        "drive_time_minutes": float(dt.drive_time_minutes),
                        "distance_km": float(dt.distance_km) if dt.distance_km else 0,
                        "geometry": {"type": "Point", "coordinates": [float(to_shape(node.geometry).x), float(to_shape(node.geometry).y)]},
                        "has_first_aid_kit": node.has_first_aid_kit,
                        "has_trained_staff": node.has_trained_staff,
                        "operating_hours": node.operating_hours
                    }
                    for dt, node in rows
                ]

        # Fallback: direct routing
        stmt = select(FirstAidNode).where(FirstAidNode.is_active == True)
        result = await self.db.execute(stmt)
        nodes = result.scalars().all()

        node_list = []
        for node in nodes:
            geom = to_shape(node.geometry)
            route = await self.routing.get_route(lon, lat, geom.x, geom.y)
            if route:
                node_list.append({
                    "id": node.id,
                    "node_id": node.id,
                    "name": node.name,
                    "node_type": node.node_type,
                    "address": node.address,
                    "phone": node.phone,
                    "drive_time_minutes": route["duration_minutes"],
                    "distance_km": route["distance_km"],
                    "geometry": {"type": "Point", "coordinates": [geom.x, geom.y]},
                    "has_first_aid_kit": node.has_first_aid_kit,
                    "has_trained_staff": node.has_trained_staff,
                    "operating_hours": node.operating_hours
                })

        node_list.sort(key=lambda x: x["drive_time_minutes"])
        return node_list

    async def _get_ambulance_eta(self, corridor_id: UUID, lon: float, lat: float) -> float:
        """Get estimated ambulance arrival time from nearest base"""
        # Try cached drive-time matrix first
        grid_cell = await self._find_nearest_grid_cell(corridor_id, lon, lat)
        if grid_cell:
            stmt = (
                select(DriveTimeMatrix, AmbulanceBase)
                .join(AmbulanceBase, DriveTimeMatrix.to_id == AmbulanceBase.id)
                .where(
                    DriveTimeMatrix.corridor_id == corridor_id,
                    DriveTimeMatrix.from_type == "grid_cell",
                    DriveTimeMatrix.from_id == grid_cell.id,
                    DriveTimeMatrix.to_type == "ambulance_base",
                    AmbulanceBase.is_active == True
                )
                .order_by(DriveTimeMatrix.drive_time_minutes)
                .limit(1)
            )
            result = await self.db.execute(stmt)
            row = result.first()
            if row:
                return float(row[0].drive_time_minutes)

        # Fallback: direct routing to nearest base
        stmt = select(AmbulanceBase).where(AmbulanceBase.is_active == True)
        result = await self.db.execute(stmt)
        bases = result.scalars().all()

        min_eta = 30.0  # Default fallback
        for base in bases:
            geom = to_shape(base.geometry)
            route = await self.routing.get_route(lon, lat, geom.x, geom.y)
            if route and route["duration_minutes"] < min_eta:
                min_eta = route["duration_minutes"]

        return min_eta

    def _get_first_aid_steps(self, language: str) -> List[str]:
        """Get first aid steps in specified language"""
        steps = {
            "en": [
                "1. Call 108 or 112 immediately",
                "2. Check if person is responsive - tap and shout",
                "3. If bleeding: apply firm direct pressure with clean cloth",
                "4. Do NOT move the person unless in immediate danger",
                "5. Do NOT remove any object impaled in the body",
                "6. Keep the person warm - cover with blanket/clothing",
                "7. If unconscious but breathing: place in recovery position",
                "8. Do NOT give anything to eat or drink",
                "9. Stay with the person until help arrives"
            ],
            "ta": [
                "1. உடனே 108 அல்லது 112 என்ற எண்ணை அழைக்கவும்",
                "2. நபர் பதிலளிக்கிறாரா என்று பார்க்கவும் - தட்டி உரக்கச் சொல்லுங்கள்",
                "3. இரத்தம் வழிந்தால்: சுத்தமான துணியால் வலுவாக அழுத்தம் கொடுங்கள்",
                "4. உடனடி ஆபத்து இல்லாவிட்டால் நபரை அசைக்க வேண்டாம்",
                "5. உடலில் துளையிட்ட பொருளை எடுக்க வேண்டாம்",
                "6. நபரை வெப்பமாக வைக்கவும் - போர்வை அல்லது துணியால் மூடவும்",
                "7. மயக்கமாக இருந்தாலும் மூச்சு விட்டால்: பக்கம் படுக்க வைக்கவும்",
                "8. எதையும் சாப்பிடவோ குடிக்கவோ கொடுக்க வேண்டாம்",
                "9. உதவி வரும் வரை நபருடன் இருங்கள்"
            ],
            "hi": [
                "1. तुरंत 108 या 112 पर कॉल करें",
                "2. जांचें कि व्यक्ति प्रतिक्रिया दे रहा है या नहीं - थपथपाएं और चिल्लाएं",
                "3. अगर खून बह रहा है: साफ कपड़े से मजबूती से सीधा दबाव डालें",
                "4. तत्काल खतरे न होने पर व्यक्ति को न हिलाएं",
                "5. शरीर में घुसी किसी चीज को न निकालें",
                "6. व्यक्ति को गर्म रखें - कंबल/कपड़े से ढकें",
                "7. अगर बेहोश लेकिन सांस ले रहा है: रिकवरी पोजीशन में रखें",
                "8. कुछ भी खाने या पीने को न दें",
                "9. मदद आने तक व्यक्ति के साथ रहें"
            ]
        }
        return steps.get(language, steps["en"])

    def _get_good_samaritan_note(self, language: str) -> str:
        """Get Good Samaritan protection note"""
        notes = {
            "en": "Good Samaritan Law: You are protected from legal liability when helping a crash victim in good faith. No police harassment, no payment demands.",
            "ta": "நல்ல சமரித்தான் சட்டம்: நல்ல நோக்கத்துடன் விபத்து பாதிக்கப்பட்டவருக்கு உதவும்போது நீங்கள் சட்டப்பூர்வ பொறுப்பிலிருந்து பாதுகாக்கப்படுகிறீர்கள். போலீஸ் தொந்தரவு இல்லை, பணம் கேட்கப்படாது.",
            "hi": "गुड समरिटन कानून: नेक नीयत से दुर्घटना पीड़ित की मदद करने पर आप कानूनी दायित्व से सुरक्षित हैं। कोई पुलिस परेशानी नहीं, कोई भुगतान मांग नहीं।"
        }
        return notes.get(language, notes["en"])

    def _get_cashless_scheme_note(self, language: str) -> str:
        """Get cashless crash treatment scheme note"""
        notes = {
            "en": "Government Cashless Crash Treatment Scheme: Available at empanelled hospitals. Verify details with hospital or call 108. (Mark scheme details as 'verify before citing')",
            "ta": "அரசு பணமில்லாத விபத்து சிகிச்சை திட்டம்: இருபிடிக்கப்பட்ட மருத்துவமனைகளில் கிடைக்கும். விவரங்களை மருத்துவமனையுடன் சரிபார்க்கவும் அல்லது 108 அழைக்கவும். (இதை 'சரிபார்க்கவும்' என குறிக்கவும்)",
            "hi": "सरकारी कैशलेस क्रैश उपचार योजना: सूचीबद्ध अस्पतालों में उपलब्ध। विवरण अस्पताल से सत्यापित करें या 108 पर कॉल करें। (इसे 'उद्धृत करने से पहले सत्यापित करें' के रूप में चिह्नित करें)"
        }
        return notes.get(language, notes["en"])