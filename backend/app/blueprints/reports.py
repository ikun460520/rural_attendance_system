"""统计报表接口。"""

from datetime import date

from flask import Blueprint, jsonify, request
from sqlalchemy import func

from ..extensions import db
from ..models import (
    Attendance,
    AttendanceStatus,
    Position,
    Role,
    Subsidy,
    Village,
    Worker,
)
from ..security import current_user, month_range, staff_required

reports_bp = Blueprint("reports", __name__)


@reports_bp.get("/attendance")
@staff_required
def attendance_report():
    """按月统计每人的出勤天数与异常次数。"""
    user = current_user()
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    start, end = month_range(month)

    query = (
        db.session.query(Attendance, Worker, Position)
        .join(Worker, Attendance.worker_id == Worker.id)
        .join(Position, Attendance.position_id == Position.id)
        .filter(Attendance.work_date >= start, Attendance.work_date <= end)
    )
    if user.role == Role.WORKER and user.worker:
        query = query.filter(Attendance.worker_id == user.worker.id)
    elif user.role == Role.SUPERVISOR and user.village_id:
        query = query.filter(Position.village_id == user.village_id)

    buckets = {}
    for record, worker, position in query.all():
        key = worker.id
        item = buckets.setdefault(key, {
            "worker_id": worker.id,
            "worker_name": worker.user.real_name if worker.user else "",
            "village_name": position.village.name if position.village else "",
            "position_name": position.name,
            "days": 0,
            "minutes": 0,
            "normal": 0,
            "late": 0,
            "early": 0,
            "leave": 0,
            "absent": 0,
        })
        if record.status in AttendanceStatus.COUNTABLE:
            item["days"] += 1
            item["minutes"] += record.work_minutes or 0
        item[record.status] = item.get(record.status, 0) + 1

    rows = sorted(buckets.values(), key=lambda x: -x["days"])
    return jsonify({"month": month, "rows": rows})


@reports_bp.get("/subsidy")
@staff_required
def subsidy_report():
    """按月统计各村补贴发放情况。"""
    user = current_user()
    month = request.args.get("month") or date.today().strftime("%Y-%m")

    query = (
        db.session.query(Subsidy, Worker, Village)
        .join(Worker, Subsidy.worker_id == Worker.id)
        .join(Village, Worker.village_id == Village.id)
        .filter(Subsidy.month == month)
    )
    if user.role == Role.WORKER and user.worker:
        query = query.filter(Subsidy.worker_id == user.worker.id)

    buckets = {}
    for record, worker, village in query.all():
        item = buckets.setdefault(village.id, {
            "village_name": village.name,
            "people": 0,
            "days": 0,
            "amount": 0.0,
            "paid": 0.0,
        })
        item["people"] += 1
        item["days"] += record.attend_days or 0
        item["amount"] = round(item["amount"] + (record.amount or 0), 2)
        if record.status == "paid":
            item["paid"] = round(item["paid"] + (record.amount or 0), 2)

    rows = sorted(buckets.values(), key=lambda x: -x["amount"])
    total = round(sum(item["amount"] for item in rows), 2)
    return jsonify({"month": month, "total": total, "rows": rows})


@reports_bp.get("/status")
@staff_required
def status_report():
    """考勤状态构成，用于饼图。"""
    user = current_user()
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    start, end = month_range(month)

    query = Attendance.query.filter(
        Attendance.work_date >= start, Attendance.work_date <= end
    )
    if user.role == Role.WORKER and user.worker:
        query = query.filter(Attendance.worker_id == user.worker.id)

    rows = query.all()
    counter = {}
    for record in rows:
        counter[record.status] = counter.get(record.status, 0) + 1

    result = [
        {"status": key, "label": AttendanceStatus.LABELS.get(key, key), "value": value}
        for key, value in counter.items()
    ]
    return jsonify({"month": month, "rows": result})


@reports_bp.get("/trend")
@staff_required
def trend_report():
    """近六个月补贴总额趋势。"""
    from datetime import date as _date

    user = current_user()
    points = []
    today = _date.today()

    for offset in range(5, -1, -1):
        year = today.year
        month = today.month - offset
        while month <= 0:
            month += 12
            year -= 1
        label = f"{year}-{month:02d}"

        query = db.session.query(func.coalesce(func.sum(Subsidy.amount), 0.0)).filter(
            Subsidy.month == label,
            Subsidy.status.in_(["approved", "paid"]),
        )
        if user.role == Role.WORKER and user.worker:
            query = query.filter(Subsidy.worker_id == user.worker.id)

        points.append({"month": label, "amount": round(query.scalar() or 0, 2)})

    return jsonify({"points": points})
