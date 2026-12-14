"""
WhatsApp Service - Mocked WhatsApp Business Cloud API adapter
For prototype: simulates WhatsApp message flow with a chat simulator
"""

import structlog
import hashlib
import json
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID

from app.services.dispatch_service import DispatchService
from app.schemas.whatsapp import (
    WhatsAppIncomingMessage,
    WhatsAppMessageResponse,
    WhatsAppMessageRequest,
    WhatsAppInteractiveRequest
)
from app.core.config import settings

logger = structlog.get_logger()


class WhatsAppService:
    """
    Mock WhatsApp Business Cloud API adapter.
    In production, this would integrate with Meta's WhatsApp Business Cloud API.
    """

    def __init__(self, dispatch_service: DispatchService):
        self.dispatch_service = dispatch_service
        # In-memory session store for prototype
        self.sessions: Dict[str, Dict] = {}

    async def handle_webhook(self, payload: Dict[str, Any]) -> WhatsAppMessageResponse:
        """Handle incoming WhatsApp webhook from Meta"""
        try:
            entry = payload.get("entry", [])
            for e in entry:
                changes = e.get("changes", [])
                for change in changes:
                    value = change.get("value", {})
                    messages = value.get("messages", [])
                    for msg in messages:
                        await self._process_message(msg)
            return WhatsAppMessageResponse(success=True)
        except Exception as e:
            logger.error("whatsapp_webhook_error", error=str(e))
            return WhatsAppMessageResponse(success=False, error=str(e))

    async def _process_message(self, msg: Dict[str, Any]) -> Optional[Dict]:
        """Process incoming message and generate response"""
        from_number = msg.get("from")
        msg_id = msg.get("id")
        msg_type = msg.get("type")
        timestamp = msg.get("timestamp")

        if not from_number:
            return None

        # Get or create session
        session = self.sessions.get(from_number, {"language": "en", "state": "initial"})

        response_text = ""
        interactive = None

        if msg_type == "text":
            text = msg.get("text", {}).get("body", "").strip().lower()

            if text in ["hi", "hello", "start", "help", "hindi", "tamil", "english"]:
                response_text, interactive = self._handle_greeting(text, session)

            elif text in ["1", "2", "3"] and session["state"] == "language_select":
                response_text = self._handle_language_selection(text, session)

            else:
                response_text = self._handle_unknown(text, session)

        elif msg_type == "location":
            location = msg.get("location", {})
            lat = location.get("latitude")
            lon = location.get("longitude")
            if lat and lon:
                response_text = await self._handle_location(from_number, lat, lon, session)

        elif msg_type == "interactive":
            interactive_data = msg.get("interactive", {})
            response_text = await self._handle_interactive(from_number, interactive_data, session)

        # Update session
        self.sessions[from_number] = session

        # Send response (mock)
        if response_text:
            await self._send_message(from_number, response_text)
        if interactive:
            await self._send_interactive(from_number, interactive)

        return {"from": from_number, "response": response_text}

    def _handle_greeting(self, text: str, session: Dict) -> tuple[str, Optional[Dict]]:
        """Handle initial greeting"""
        if text == "hindi":
            session["language"] = "hi"
            session["state"] = "initial"
            return "नमस्ते! गोल्डन आवर ग्रिड में आपका स्वागत है। कृपया अपना स्थान साझा करें।", None
        elif text == "tamil":
            session["language"] = "ta"
            session["state"] = "initial"
            return "வணக்கம்! गोल्डन आवर ग्रिड-க்கு வரவேற்கிறோம். உங்கள் இருப்பிடத்தை பகிரவும்.", None
        else:
            # Show language selection
            session["state"] = "language_select"
            return (
                "Welcome to Golden Hour Grid. Please select your language / भाषा चुनें / மொழியைத் தேர்ந்தெடுக்கவும்:\n\n"
                "1. English\n2. हिंदी\n3. தமிழ்",
                {
                    "type": "list",
                    "header": {"type": "text", "text": "Select Language"},
                    "body": {"text": "Choose your preferred language"},
                    "action": {
                        "button": "Select",
                        "sections": [{
                            "title": "Languages",
                            "rows": [
                                {"id": "lang_en", "title": "English", "description": "English"},
                                {"id": "lang_hi", "title": "हिंदी", "description": "Hindi"},
                                {"id": "lang_ta", "title": "தமிழ்", "description": "Tamil"}
                            ]
                        }]
                    }
                }
            )

    def _handle_language_selection(self, choice: str, session: Dict) -> str:
        """Handle language selection"""
        languages = {"1": "en", "2": "hi", "3": "ta"}
        session["language"] = languages.get(choice, "en")
        session["state"] = "awaiting_location"

        prompts = {
            "en": "Please share your location (tap the paperclip → Location) or type a landmark and km marker (e.g., 'Tindivanam KM 180').",
            "hi": "कृपया अपना स्थान साझा करें (पेपरक्लिप → स्थान) या लैंडमार्क और किमी मार्कर टाइप करें (जैसे 'Tindivanam KM 180')।",
            "ta": "உங்கள் இருப்பிடத்தை பகிரவும் (பேப்பர் Клиپس → இருப்பிடம்) அல்லது லா�ண்ட் மார்க் மற்றும் கிமீ மார்க்கர் தட்டச்சு செய்யவும் (எ.கா., 'Tindivanam KM 180')।"
        }
        return prompts.get(session["language"], prompts["en"])

    async def _handle_location(
        self,
        from_number: str,
        lat: float,
        lon: float,
        session: Dict
    ) -> str:
        """Handle location message - dispatch emergency"""
        corridor_id = UUID(settings.PILOT_CORRIDOR_ID)

        # Hash phone for privacy
        phone_hash = hashlib.sha256(from_number.encode()).hexdigest()[:16]

        dispatch = await self.dispatch_service.dispatch(
            corridor_id=corridor_id,
            latitude=lat,
            longitude=lon,
            language=session["language"],
            location_source="gps",
            channel="whatsapp",
            caller_phone_hash=phone_hash
        )

        session["state"] = "completed"
        return self._format_dispatch_response(dispatch, session["language"])

    async def _handle_interactive(
        self,
        from_number: str,
        interactive: Dict,
        session: Dict
    ) -> str:
        """Handle interactive button/list responses"""
        button_reply = interactive.get("button_reply")
        list_reply = interactive.get("list_reply")

        if list_reply and list_reply.get("id", "").startswith("lang_"):
            lang_code = list_reply["id"].split("_")[1]
            return self._handle_language_selection({"en": "1", "hi": "2", "ta": "3"}.get(lang_code, "1"), session)

        return ""

    def _handle_unknown(self, text: str, session: Dict) -> str:
        """Handle unknown input"""
        prompts = {
            "en": "Please share your location using the 📍 button or type a landmark (e.g., 'Tindivanam KM 180').",
            "hi": "कृपया 📍 बटन से अपना स्थान साझा करें या लैंडमार्क टाइप करें (जैसे 'Tindivanam KM 180')।",
            "ta": "📍 பொதுமே உங்கள் இருப்பிடத்தை பகிரவும் அல்லது லா�ண்ட் மார்க் தட்டச்சு செய்யவும் (எ.கா., 'Tindivanam KM 180')।"
        }
        return prompts.get(session["language"], prompts["en"])

    def _format_dispatch_response(self, dispatch, language: str) -> str:
        """Format dispatch response for WhatsApp"""
        hosp = dispatch.recommended_hospital
        node = dispatch.recommended_first_aid_node

        templates = {
            "en": (
                "🚑 *EMERGENCY DISPATCH*\n\n"
                f"*Nearest Trauma Hospital:* {hosp.name if hosp else 'N/A'}\n"
                f"📍 {hosp.address if hosp else ''}\n"
                f"📞 {hosp.phone if hosp else ''}\n"
                f"🚗 {hosp.drive_time_minutes:.0f} min ({hosp.distance_km:.1f} km)\n"
                f"🩸 Blood Bank: {'Yes' if hosp and hosp.has_blood_bank else 'No'}\n"
                f"🏥 Trauma Level: {hosp.trauma_level if hosp else 'N/A'}\n\n"
                f"*Nearest First-Aid Node:* {node.name if node else 'N/A'}\n"
                f"📍 {node.address if node else ''}\n"
                f"📞 {node.phone if node else ''}\n"
                f"🚗 {node.drive_time_minutes:.0f} min\n\n"
                f"*Call Emergency:* 108 or 112\n"
                f"*Est. Ambulance:* {dispatch.estimated_ambulance_arrival_minutes:.0f} min\n"
                f"*Est. Hospital:* {dispatch.estimated_hospital_arrival_minutes:.0f} min\n\n"
                f"*First Aid:*\n" + "\n".join(dispatch.first_aid_steps[:3]) + "\n\n"
                f"{dispatch.good_samaritan_note}\n\n"
                f"⚠️ {dispatch.cashless_scheme_note}"
            ),
            "hi": (
                "🚑 *आपातकालीन प्रेषण*\n\n"
                f"*निकटतम ट्रॉमा अस्पताल:* {hosp.name if hosp else 'N/A'}\n"
                f"📍 {hosp.address if hosp else ''}\n"
                f"📞 {hosp.phone if hosp else ''}\n"
                f"🚗 {hosp.drive_time_minutes:.0f} मिनट ({hosp.distance_km:.1f} किमी)\n"
                f"🩸 ब्लड बैंक: {'हाँ' if hosp and hosp.has_blood_bank else 'नहीं'}\n"
                f"🏥 ट्रॉमा स्तर: {hosp.trauma_level if hosp else 'N/A'}\n\n"
                f"*निकटतम प्राथमिक सहायता:* {node.name if node else 'N/A'}\n"
                f"📍 {node.address if node else ''}\n"
                f"📞 {node.phone if node else ''}\n"
                f"🚗 {node.drive_time_minutes:.0f} मिनट\n\n"
                f"*आपातकालीन कॉल:* 108 या 112\n"
                f"*अनुमानित एम्बुलेंस:* {dispatch.estimated_ambulance_arrival_minutes:.0f} मिनट\n"
                f"*अनुमानित अस्पताल:* {dispatch.estimated_hospital_arrival_minutes:.0f} मिनट\n\n"
                f"{dispatch.good_samaritan_note}\n\n"
                f"⚠️ {dispatch.cashless_scheme_note}"
            ),
            "ta": (
                "🚑 *அவசர அனுப்புதல்*\n\n"
                f"*அருகிலுள்ள ட்ராமா மருத்துவமனை:* {hosp.name if hosp else 'N/A'}\n"
                f"📍 {hosp.address if hosp else ''}\n"
                f"📞 {hosp.phone if hosp else ''}\n"
                f"🚗 {hosp.drive_time_minutes:.0f} நிமிடம் ({hosp.distance_km:.1f} கிமீ)\n"
                f"🩸 இரத்த சேமிப்பு: {'ஆம்' if hosp and hosp.has_blood_bank else 'இல்லை'}\n"
                f"🏥 ட்ராமா நிலை: {hosp.trauma_level if hosp else 'N/A'}\n\n"
                f"*அருகிலுள்ள முதன்மை உதவி:* {node.name if node else 'N/A'}\n"
                f"📍 {node.address if node else ''}\n"
                f"📞 {node.phone if node else ''}\n"
                f"🚗 {node.drive_time_minutes:.0f} நிமிடம்\n\n"
                f"*அவசர கால்:* 108 அல்லது 112\n"
                f"*அனுமானicha அம்புலன்ஸ்:* {dispatch.estimated_ambulance_arrival_minutes:.0f} நிமிடம்\n"
                f"*அனுமானicha மருத்துவமனை:* {dispatch.estimated_hospital_arrival_minutes:.0f} நிமிடம்\n\n"
                f"{dispatch.good_samaritan_note}\n\n"
                f"⚠️ {dispatch.cashless_scheme_note}"
            )
        }
        return templates.get(language, templates["en"])

    async def _send_message(self, to: str, text: str):
        """Mock send message - in production calls WhatsApp Cloud API"""
        logger.info("whatsapp_send_mock", to=to, text_preview=text[:50])

    async def _send_interactive(self, to: str, interactive: Dict):
        """Mock send interactive message"""
        logger.info("whatsapp_send_interactive_mock", to=to, type=interactive.get("type"))

    async def simulate_chat(self, messages: list[Dict]) -> list[Dict]:
        """Simulator for demo - processes a sequence of messages"""
        responses = []
        for msg in messages:
            resp = await self._process_message(msg)
            responses.append(resp)
        return responses