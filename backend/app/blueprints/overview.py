"""工作台概览数据。"""

from datetime import date

from flask import Blueprint, jsonify
from sqlalchemy import func

from ..extensions import db
from ..models import (
    Assignment,
    Attendance,
    Position,
    Subsidy,
    SubsidyStatus,
    User,
    Worker,
    Role,
)
from ..security import current_user, staff_required

overview_bp = Blueprint("overview", __name__)


@overview_bp.get("/summary")
@staff_required
def summary():
    user = current_user()
    today = date.today()
    month = today.strftime("%Y-%m")

    if user.role == Role.WORKER and user.worker:
        worker = user.worker
        attend_days = Attendance.query.filter(
            Attendance.worker_id == worker.id,
            Attendance.work_date >= date(today.year, today.month, 1),
            Attendance.status.in_(["normal", "late", "early"]),
        ).count()
        amount = (
            db.session.query(func.coalesce(func.sum(Subsidy.amount), 0.0))
            .filter(Subsidy.worker_id == worker.id, Subsidy.month == month)
            .scalar()
        )
        today_att = Attendance.query.filter_by(
            worker_id=worker.id, work_date=today
        ).first()
        return jsonify({
            "role": user.role,
            "month": month,
            "cards": [
                {"label": "本月出勤", "value": attend_days, "unit": "天"},
                {"label": "本月补贴", "value": round(amount or 0, 2), "unit": "元"},
                {"label": "在岗岗位", "value": 1 if worker.active_assignment else 0, "unit": "个"},
                {"label": "今日考勤", "value": (today_att.status_label if today_att else "未签到"), "unit": ""},
            ],
        })

    position_count = Position.query.filter_by(status="active").count()
    worker_count = Worker.query.count()
    today_records = Attendance.query.filter_by(work_date=today).all()
    normal_today = len([a for a in today_records if a.status in ("normal", "late", "early")])
    pending_subsidy = Subsidy.query.filter_by(status=SubsidyStatus.SUBMITTED).count()
    month_amount = (
        db.session.query(func.coalesce(func.sum(Subsidy.amount), 0.0))
        .filter(Subsidy.month == month,
                Subsidy.status.in_([SubsidyStatus.APPROVED, SubsidyStatus.PAID]))
        .scalar()
    )

    villages = []
    if user.role == Role.ADMIN:
        rows = (
            db.session.query(Assignment.position_id, func.count(Assignment.id))
            .filter(Assignment.status == "active")
            .group_by(Assignment.position_id)
            .all()
        )
        villages = [{"position_id": pid, "total": total} for pid, total in rows]

    return jsonify({
        "role": user.role,
        "month": month,
        "cards": [
            {"label": "在岗岗位", "value": position_count, "unit": "个"},
            {"label": "在册人员", "value": worker_count, "unit": "人"},
            {"label": "今日出勤", "value": normal_today, "unit": "人"},
            {"label": "待审批补贴", "value": pending_subsidy, "unit": "单"},
            {"label": "本月已批补贴", "value": round(month_amount or 0, 2), "unit": "元"},
        ],
        "position_distribution": villages,
    })


@overview_bp.get("/todo")
@staff_required
def todo():
    """返回待办事项，用于工作台列表。"""
    user = current_user()
    items = []
    if user.role in (Role.ADMIN, Role.SUPERVISOR):
        pending_review = Attendance.query.filter_by(review_status="pending").count()
        if pending_review:
            items.append({"type": "attendance", "title": "考勤待审核", "count": pending_review})
        submitted = Subsidy.query.filter_by(status=SubsidyStatus.SUBMITTED).count()
        if submitted:
            items.append({"type": "subsidy", "title": "补贴待审批", "count": submitted})
        pending_leave = db.session.query(func.count()).select_from(
            Attendance
        ).filter(Attendance.status == "leave").scalar()
        if pending_leave:
            items.append({"type": "leave", "title": "请假记录", "count": pending_leave})
    return jsonify(items)
