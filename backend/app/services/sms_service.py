"""
SMS Service - Mocked SMS gateway for missed-call and SMS fallback
"""

import structlog
import hashlib
import re
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID

from app.services.dispatch_service import DispatchService
from app.schemas.sms import SMSDispatchResponse, SMSIncomingRequest
from app.core.config import settings

logger = structlog.get_logger()


class SMSService:
    """
    Mock SMS Gateway adapter.
    Supports:
    - Missed call with location via USSD-like follow-up or SMS keyword
    - SMS with location (landmark + km marker, or coarse cell area)
    In production, integrate with a real SMS provider (Twilio, Plivo, Kaleyra, etc.)
    """

    # SMS keywords for the prototype
    KEYWORDS = {
        "en": "HELP",
        "hi": "मदद",
        "ta": "உதவி"
    }
    MISSED_CALL_NUMBER = "1800-XXX-XXXX"  # Placeholder

    def __init__(self, dispatch_service: DispatchService):
        self.dispatch_service = dispatch_service
        # In-memory state for prototype
        self.pending_missed_calls: Dict[str, Dict] = {}

    async def handle_incoming_sms(self, request: SMSIncomingRequest) -> SMSDispatchResponse:
        """Process incoming SMS with location info"""
        from_number = request.from_number
        body = request.body.strip()
        phone_hash = hashlib.sha256(from_number.encode()).hexdigest()[:16]

        # Parse location from SMS body
        location = self._parse_location(body)

        if not location:
            # Send help message
            help_msg = self._get_help_message("en")  # default
            await self._send_sms(from_number, help_msg)
            return SMSDispatchResponse(
                to=from_number,
                body=help_msg,
                hospital_name="", hospital_phone="", hospital_distance_km=0, hospital_drive_time_minutes=0,
                first_aid_node_name="", first_aid_node_phone="", first_aid_node_distance_km=0, first_aid_node_drive_time_minutes=0,
                emergency_numbers={"108": "108", "112": "112"},
                first_aid_steps=[]
            )

        lat, lon, language, landmark = location

        # Dispatch
        corridor_id = UUID(settings.PILOT_CORRIDOR_ID)
        dispatch = await self.dispatch_service.dispatch(
            corridor_id=corridor_id,
            latitude=lat,
            longitude=lon,
            language=language,
            location_source="sms_landmark",
            channel="sms",
            caller_phone_hash=phone_hash
        )

        # Format SMS response (concise for 160-char limit)
        response = self._format_sms_response(dispatch, language, landmark)

        # In prototype, we'd send this back via SMS gateway
        await self._send_sms(from_number, response["body"])

        return SMSDispatchResponse(
            to=from_number,
            body=response["body"],
            hospital_name=dispatch.recommended_hospital.name if dispatch.recommended_hospital else "",
            hospital_phone=dispatch.recommended_hospital.phone if dispatch.recommended_hospital else "",
            hospital_distance_km=dispatch.recommended_hospital.distance_km if dispatch.recommended_hospital else 0,
            hospital_drive_time_minutes=dispatch.recommended_hospital.drive_time_minutes if dispatch.recommended_hospital else 0,
            first_aid_node_name=dispatch.recommended_first_aid_node.name if dispatch.recommended_first_aid_node else "",
            first_aid_node_phone=dispatch.recommended_first_aid_node.phone if dispatch.recommended_first_aid_node else "",
            first_aid_node_distance_km=dispatch.recommended_first_aid_node.distance_km if dispatch.recommended_first_aid_node else 0,
            first_aid_node_drive_time_minutes=dispatch.recommended_first_aid_node.drive_time_minutes if dispatch.recommended_first_aid_node else 0,
            emergency_numbers=dispatch.emergency_numbers,
            first_aid_steps=dispatch.first_aid_steps[:2]
        )

    async def handle_missed_call(self, from_number: str) -> str:
        """
        Handle missed call - in real system, this would:
        1. Detect missed call via telephony provider webhook
        2. Send SMS with keyword + rough cell tower location
        3. Or trigger USSD menu
        For prototype: we return the SMS that would be sent
        """
        phone_hash = hashlib.sha256(from_number.encode()).hexdigest()[:16]

        # Store pending missed call
        self.pending_missed_calls[from_number] = {
            "timestamp": datetime.utcnow(),
            "phone_hash": phone_hash
        }

        # Send SMS with keyword and rough location (cell tower area)
        # In real impl, we'd get cell tower location from telco
        response = (
            f"Golden Hour Grid: You missed-called {self.MISSED_CALL_NUMBER}.\n"
            f"Reply with: HELP <landmark> KM<marker> (e.g., HELP Tindivanam KM180)\n"
            f"Or HELP GPS if you have data.\n"
            f"Languages: HELP EN / HELP HI / HELP TA"
        )

        await self._send_sms(from_number, response)
        return response

    async def handle_missed_call_followup(self, from_number: str, body: str) -> SMSDispatchResponse:
        """Handle SMS follow-up after missed call"""
        if from_number not in self.pending_missed_calls:
            return await self.handle_incoming_sms(SMSIncomingRequest(from_number=from_number, body=body))

        return await self.handle_incoming_sms(SMSIncomingRequest(from_number=from_number, body=body))

    def _parse_location(self, body: str) -> Optional[tuple]:
        """
        Parse location from SMS body.
        Formats:
        - HELP Tindivanam KM180
        - HELP EN Tindivanam KM180
        - HELP GPS 12.1234 79.5678
        - मदद Tindivanam KM180
        - உதவி Tindivanam KM180
        """
        body_lower = body.lower()

        # Detect language
        language = "en"
        if body_lower.startswith("मदद") or body_lower.startswith("hi"):
            language = "hi"
        elif body_lower.startswith("உதவி") or body_lower.startswith("ta"):
            language = "ta"
        elif body_lower.startswith("help en"):
            language = "en"
        elif body_lower.startswith("help hi"):
            language = "hi"
        elif body_lower.startswith("help ta"):
            language = "ta"

        # Remove keyword prefix
        for kw in self.KEYWORDS.values():
            if body_lower.startswith(kw.lower()):
                body = body[len(kw):].strip()
                break
        else:
            # Try English keyword
            if body_lower.startswith("help"):
                body = body[4:].strip()

        # GPS format: "GPS 12.1234 79.5678"
        gps_match = re.search(r'gps\s+(-?\d+\.?\d*)\s+(-?\d+\.?\d*)', body, re.IGNORECASE)
        if gps_match:
            lat, lon = float(gps_match.group(1)), float(gps_match.group(2))
            return (lat, lon, language, "GPS")

        # Landmark format: "Tindivanam KM180" or "KM 180 near Tindivanam"
        km_match = re.search(r'km\s*(\d+)', body, re.IGNORECASE)
        if km_match:
            km = int(km_match.group(1))
            # Approximate lat/lon for NH-32 corridor based on km
            lat, lon = self._km_to_coords(km)
            landmark = re.sub(r'km\s*\d+', '', body, flags=re.IGNORECASE).strip()
            return (lat, lon, language, landmark or f"KM {km}")

        # Fallback: try to find any landmark in our known list
        landmarks = {
            "chennai": (13.0827, 80.2707),
            "sriperumbudur": (12.9667, 79.9432),
            "kanchipuram": (12.8342, 79.7037),
            "chengalpattu": (12.6945, 79.9865),
            "tindivanam": (12.2300, 79.6500),
            "villupuram": (11.9416, 79.4929),
            "ulundurpet": (11.7200, 79.2800),
            "cuddalore": (11.7482, 79.7587),
            "panruti": (11.7700, 79.5500),
            "thanjavur": (10.7870, 79.1378),
            "trichy": (10.7905, 78.7047),
            "tiruchirappalli": (10.7905, 78.7047)
        }

        for landmark, coords in landmarks.items():
            if landmark in body_lower:
                return (coords[0], coords[1], language, landmark.title())

        return None

    def _km_to_coords(self, km: int) -> tuple:
        """Approximate coordinates along NH-32 based on km from Chennai"""
        # Linear interpolation along corridor
        points = [
            (0, 13.0827, 80.2707),      # Chennai
            (40, 12.9667, 79.9432),     # Sriperumbudur
            (75, 12.8342, 79.7037),     # Kanchipuram
            (100, 12.6945, 79.9865),    # Chengalpattu
            (150, 12.2300, 79.6500),    # Tindivanam
            (180, 11.9416, 79.4929),    # Villupuram
            (210, 11.7200, 79.2800),    # Ulundurpet
            (240, 11.7482, 79.7587),    # Cuddalore
            (270, 10.7870, 79.1378),    # Thanjavur
            (330, 10.7905, 78.7047),    # Trichy
        ]

        # Find segment
        for i in range(len(points) - 1):
            km1, lat1, lon1 = points[i]
            km2, lat2, lon2 = points[i + 1]
            if km1 <= km <= km2:
                t = (km - km1) / (km2 - km1)
                lat = lat1 + t * (lat2 - lat1)
                lon = lon1 + t * (lon2 - lon1)
                return (lat, lon)

        # Beyond range
        if km < points[0][0]:
            return (points[0][1], points[0][2])
        return (points[-1][1], points[-1][2])

    def _get_help_message(self, language: str) -> str:
        """Get help message in specified language"""
        messages = {
            "en": f"Golden Hour Grid: SMS HELP <landmark> KM<marker> (e.g., HELP Tindivanam KM180). Or HELP GPS <lat> <lon>. Missed call: {self.MISSED_CALL_NUMBER}",
            "hi": f"गोल्डन आवर ग्रिड: एसएमएस मदद <लैंडमार्क> KM<मार्कर> (जैसे, मदद Tindivanam KM180)। या मदद GPS <lat> <lon>। मिस्ड कॉल: {self.MISSED_CALL_NUMBER}",
            "ta": f"கோல்டன் ஆவர் அலகு: எஸ்எம்எஸ் உதவி <ல்மார்க்> KM<மார்க்கர்> (எ.கா., உதவி Tindivanam KM180). அல்லது உதவி GPS <அகலம்> <நெட்லம்>. மిస்ட் கால்: {self.MISSED_CALL_NUMBER}"
        }
        return messages.get(language, messages["en"])

    def _format_sms_response(self, dispatch, language: str, landmark: str) -> Dict:
        """Format concise SMS response (under 160 chars if possible)"""
        hosp = dispatch.recommended_hospital
        node = dispatch.recommended_first_aid_node

        templates = {
            "en": (
                f"Golden Hour Grid: Trauma hospital: {hosp.name if hosp else 'N/A'} "
                f"({hosp.drive_time_minutes:.0f}min, {hosp.distance_km:.0f}km). "
                f"First aid: {node.name if node else 'N/A'} ({node.drive_time_minutes:.0f}min). "
                f"Call 108/112. Est. ambulance: {dispatch.estimated_ambulance_arrival_minutes:.0f}min."
            ),
            "hi": (
                f"गोल्डन आवर ग्रिड: ट्रॉमा अस्पताल: {hosp.name if hosp else 'N/A'} "
                f"({hosp.drive_time_minutes:.0f}मिनट, {hosp.distance_km:.0f}किमी)। "
                f"प्राथमिक सहायता: {node.name if node else 'N/A'} ({node.drive_time_minutes:.0f}मिनट)। "
                f"कॉल 108/112। अनुमानित एम्बुलेंस: {dispatch.estimated_ambulance_arrival_minutes:.0f}मिनट।"
            ),
            "ta": (
                f"கோல்டன் ஆவர் அலகு: ட்ராமா மருத்துவமனை: {hosp.name if hosp else 'N/A'} "
                f"({hosp.drive_time_minutes:.0f}நிமிடம், {hosp.distance_km:.0f}கிமீ)। "
                f"முதன்மை உதவி: {node.name if node else 'N/A'} ({node.drive_time_minutes:.0f}நிமிடம்)। "
                f"அழைக்கவும் 108/112। அனுமானி அம்புலன்ஸ்: {dispatch.estimated_ambulance_arrival_minutes:.0f}நிமிடம்।"
            )
        }

        body = templates.get(language, templates["en"])
        return {"body": body}

    async def _send_sms(self, to: str, body: str):
        """Mock SMS send - in production calls SMS gateway API"""
        logger.info("sms_send_mock", to=to, body=body[:80])

    async def get_status(self) -> Dict:
        """Get service status"""
        return {
            "missed_call_number": self.MISSED_CALL_NUMBER,
            "keywords": self.KEYWORDS,
            "pending_missed_calls": len(self.pending_missed_calls)
        }