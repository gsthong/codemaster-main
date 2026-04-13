from fastapi import APIRouter, Body
from pydantic import BaseModel
from typing import List, Dict, Any
from datetime import datetime

from backend.services import analytics_service

# ==========================================
# 1. KHỞI TẠO ROUTER CỦA FASTAPI
# ==========================================
router = APIRouter()

# ==========================================
# 2. ĐỊNH NGHĨA CÁC MODEL DỮ LIỆU (PYDANTIC)
# ==========================================
class Submission(BaseModel):
    problem_id: str
    topic: str
    status: str
    time_taken_min: int
    submitted_at: datetime  # Đã thêm trường này để sau này làm logic tính Streak

def map_to_analytics_model(submissions: List[Submission]) -> List[analytics_service.AnalyticsSubmission]:
    """Chuyển đổi dữ liệu từ Dashboard Frontend sang Model chuẩn của hệ thống lõi Analytics"""
    mapped = []
    for sub in submissions:
        status_mapped = "AC" if sub.status == "Accepted" else "WA"
        mapped.append(
            analytics_service.AnalyticsSubmission(
                user_id=1,
                topic=sub.topic,
                difficulty="medium",
                status=status_mapped,
                time_used=sub.time_taken_min * 60,
                runtime_ms=sub.time_taken_min * 60 * 1000,
            )
        )
    return mapped

# ==========================================
# 3. KHAI BÁO CÁC API ENDPOINT (FASTAPI ROUTER)
# ==========================================

@router.post("/dashboard/report")
async def get_dashboard_report(submissions: List[Submission] = Body(...)):
    """API trả về dữ liệu Analytics (4 ô thống kê)"""
    if not submissions:
        return {"status": "success", "data": {"total_solved": 0, "success_rate": 0, "avg_time_min": 0, "current_streak": 0}}
        
    mapped = map_to_analytics_model(submissions)
    summary = analytics_service.compute_summary(mapped)
    
    # Tính số bài duy nhất đã giải quyết
    unique_solved = len(set(s.problem_id for s in submissions if s.status == "Accepted"))
    
    data = {
        "total_solved": unique_solved,
        "success_rate": summary.get("success_rate", 0),
        "avg_time_min": summary.get("avg_time_min", 0),
        "current_streak": 7  # Ghi chú: Cần logic đếm ngày liên tục dựa vào trường submitted_at
    }
    return {"status": "success", "data": data}

@router.post("/dashboard/skill-scores")
async def get_skill_scores(submissions: List[Submission] = Body(...)):
    """API trả về dữ liệu cho biểu đồ Radar thông qua Analytics Service trung tâm"""
    mapped = map_to_analytics_model(submissions)
    
    # Lấy điểm số từ hàm trung tâm
    scores = analytics_service.compute_skill_scores(mapped)
    
    # Format chuẩn để Frontend Recharts đọc được
    radar_data = [
        {"topic": topic, "proficiency": score, "fullMark": 100} 
        for topic, score in scores.items()
    ]
    
    # Đảm bảo trả về tối thiểu các kỹ năng cơ bản để biểu đồ hiển thị đều
    default_topics = {"Arrays", "Strings", "Graphs", "Dynamic Programming", "Trees", "Binary Search"}
    existing = {d["topic"] for d in radar_data}
    for t in default_topics - existing:
        radar_data.append({"topic": t, "proficiency": 0, "fullMark": 100})
        
    return {"status": "success", "data": radar_data}

@router.post("/dashboard/recommend")
async def get_recommendation():
    """API trả về gợi ý bài tập"""
    # Ghi chú: Thực tế cần request truyền vào submissions để `analytics_service.recommend_next` xử lý
    return {"status": "success", "data": {"recommended_problem": "Two Sum", "reason": "Củng cố kỹ năng Arrays"}}

@router.post("/dashboard/exam-readiness")
async def get_exam_readiness():
    """API trả về độ sẵn sàng thi"""
    return {"status": "success", "data": {"readiness_score": 72, "easy_solved": 12, "medium_solved": 10, "hard_solved": 2}}