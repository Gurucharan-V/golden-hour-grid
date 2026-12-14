"""
API v1 routes
"""

from app.api.v1 import corridors, grid, hospitals, first_aid_nodes, ambulance_bases
from app.api.v1 import placement, simulation, dispatch, scan_logs, calibration
from app.api.v1 import district_reports, emergency_cards, whatsapp, sms

__all__ = [
    "corridors",
    "grid",
    "hospitals",
    "first_aid_nodes",
    "ambulance_bases",
    "placement",
    "simulation",
    "dispatch",
    "scan_logs",
    "calibration",
    "district_reports",
    "emergency_cards",
    "whatsapp",
    "sms",
]