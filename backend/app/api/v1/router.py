"""
Main API v1 router
"""

from fastapi import APIRouter

from app.api.v1 import (
    corridors, grid, hospitals, first_aid_nodes, ambulance_bases,
    placement, simulation, dispatch, scan_logs, calibration,
    district_reports, emergency_cards, whatsapp, sms
)

router = APIRouter()

router.include_router(corridors.router, prefix="/corridors", tags=["corridors"])
router.include_router(grid.router, prefix="/grid", tags=["grid"])
router.include_router(hospitals.router, prefix="/hospitals", tags=["hospitals"])
router.include_router(first_aid_nodes.router, prefix="/first-aid-nodes", tags=["first-aid-nodes"])
router.include_router(ambulance_bases.router, prefix="/ambulance-bases", tags=["ambulance-bases"])
router.include_router(placement.router, prefix="/placement", tags=["placement"])
router.include_router(simulation.router, prefix="/simulation", tags=["simulation"])
router.include_router(dispatch.router, prefix="/dispatch", tags=["dispatch"])
router.include_router(scan_logs.router, prefix="/scan-logs", tags=["scan-logs"])
router.include_router(calibration.router, prefix="/calibration", tags=["calibration"])
router.include_router(district_reports.router, prefix="/district-reports", tags=["district-reports"])
router.include_router(emergency_cards.router, prefix="/emergency-cards", tags=["emergency-cards"])
router.include_router(whatsapp.router, prefix="/whatsapp", tags=["whatsapp"])
router.include_router(sms.router, prefix="/sms", tags=["sms"])