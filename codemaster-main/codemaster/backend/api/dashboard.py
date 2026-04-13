from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import logging

from ..db.database import get_db
from ..models import User, Submission, Problem
from ..core.security import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

from ..services import analytics_service

@router.get("/report")
async def get_dashboard_report(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Fetch real user submissions and return analytics."""
    submissions = db.query(Submission).filter(Submission.user_id == current_user.id).all()
    
    report = analytics_service.get_full_report(submissions)
    
    return {
        "summary": {
            "total_solved": report["summary"]["AC"],
            "streak": current_user.streak,
            "avg_time_min": report["summary"]["avg_time_min"],
            "success_rate": report["summary"]["success_rate"]
        },
        "skill_scores": report["skill_scores"],
        "weak_topics": [t["topic"] for t in report["weak_topics"]],
        "exam_readiness": report["exam_readiness_avg"],
        "full_analytics": report
    }

@router.post("/recommend")
@router.get("/recommend")
async def get_recommendations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Suggest problems based on weakest skills."""
    return analytics_service.get_db_recommendations(db, current_user.id)
