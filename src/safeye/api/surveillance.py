
from fastapi import APIRouter, HTTPException

from src.safeye.database.surveillance_store import SurveillanceStore


router = APIRouter(prefix="/surveillance", tags=["Surveillance"])


@router.get("/summary")
def get_summary():
    db = SurveillanceStore()
    try:
        return db.dashboard_summary()
    finally:
        db.close()


@router.get("/sessions")
def get_sessions():
    db = SurveillanceStore()
    try:
        return {"sessions": db.list_sessions()}
    finally:
        db.close()


@router.get("/incidents")
def get_incidents():
    db = SurveillanceStore()
    try:
        return {"incidents": db.list_incidents()}
    finally:
        db.close()


@router.get("/alerts")
def get_alerts():
    db = SurveillanceStore()
    try:
        return {"alerts": db.list_alerts()}
    finally:
        db.close()


@router.get("/persons/{person_id}/history")
def get_person_history(person_id: str):
    db = SurveillanceStore()
    try:
        history = db.person_history(person_id)

        if not history["tracks"]:
            raise HTTPException(
                status_code=404,
                detail="No tracking history for this person."
            )

        return history
    finally:
        db.close()
