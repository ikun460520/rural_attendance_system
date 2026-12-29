"""补贴核算业务逻辑。"""

from ..extensions import db
from ..models import Assignment, Attendance, AttendanceStatus, Position, Subsidy
from ..security import month_range


def calculate_for_worker(worker_id: int, month: str):
    """核算某人在某月的补贴，返回字典。"""
    start, end = month_range(month)

    assignment = (
        Assignment.query
        .filter_by(worker_id=worker_id, status="active")
        .order_by(Assignment.id.desc())
        .first()
    )
    if assignment is None:
        return None

    position = assignment.position
    records = (
        Attendance.query
        .filter(
            Attendance.worker_id == worker_id,
            Attendance.work_date >= start,
            Attendance.work_date <= end,
            Attendance.status.in_(AttendanceStatus.COUNTABLE),
            Attendance.review_status != "rejected",
        )
        .all()
    )

    days = len(records)
    minutes = sum(item.work_minutes or 0 for item in records)
    rate = position.daily_rate or 0
    amount = days * rate

    if position.monthly_cap and amount > position.monthly_cap:
        amount = position.monthly_cap

    return {
        "worker_id": worker_id,
        "position_id": position.id,
        "month": month,
        "attend_days": days,
        "total_minutes": minutes,
        "daily_rate": rate,
        "amount": round(amount, 2),
    }


def recalculate(month: str, worker_ids=None):
    """批量核算并写入补贴记录，保留已审批状态。"""
    query = Assignment.query.filter_by(status="active")
    if worker_ids:
        query = query.filter(Assignment.worker_id.in_(worker_ids))

    created = 0
    updated = 0
    for assignment in query.all():
        data = calculate_for_worker(assignment.worker_id, month)
        if data is None:
            continue

        record = Subsidy.query.filter_by(
            worker_id=data["worker_id"], month=month
        ).first()

        if record is None:
            record = Subsidy(
                worker_id=data["worker_id"],
                position_id=data["position_id"],
                month=month,
                attend_days=data["attend_days"],
                total_minutes=data["total_minutes"],
                daily_rate=data["daily_rate"],
                amount=data["amount"],
                status="draft",
            )
            db.session.add(record)
            created += 1
        else:
            if record.status in ("approved", "paid"):
                continue
            record.position_id = data["position_id"]
            record.attend_days = data["attend_days"]
            record.total_minutes = data["total_minutes"]
            record.daily_rate = data["daily_rate"]
            record.amount = data["amount"]
            updated += 1

    return created, updated
