"""考勤打卡与审核接口。"""

from datetime import date, datetime

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import (
    Assignment,
    Attendance,
    AttendanceStatus,
    Position,
    ReviewStatus,
    Role,
)
from ..security import current_user, manager_required, staff_required
from ..services import attendance_service

attendance_bp = Blueprint("attendance", __name__)


def _today_assignment(worker_id):
    return (
        Assignment.query
        .filter_by(worker_id=worker_id, status="active")
        .order_by(Assignment.id.desc())
        .first()
    )


@attendance_bp.get("/today")
@staff_required
def today():
    user = current_user()
    today_date = date.today()

    if user.worker is None:
        return jsonify({
            "date": today_date.isoformat(),
            "assignment": None,
            "record": None,
            "can_check_in": False,
            "can_check_out": False,
        })

    assignment = _today_assignment(user.worker.id)
    record = Attendance.query.filter_by(
        worker_id=user.worker.id, work_date=today_date
    ).first()

    return jsonify({
        "date": today_date.isoformat(),
        "assignment": assignment.to_dict() if assignment else None,
        "position": assignment.position.to_dict() if assignment else None,
        "record": record.to_dict() if record else None,
        "can_check_in": bool(assignment) and (record is None or record.check_in_at is None),
        "can_check_out": bool(record and record.check_in_at and not record.check_out_at),
    })


@attendance_bp.post("/check-in")
@staff_required
def check_in():
    user = current_user()
    if user.worker is None:
        return jsonify({"msg": "当前账号没有绑定公益岗人员档案"}), 400

    payload = request.get_json(silent=True) or {}
    assignment = _today_assignment(user.worker.id)
    if assignment is None:
        return jsonify({"msg": "尚未分配公益岗位"}), 400

    today_date = date.today()
    existing = Attendance.query.filter_by(
        worker_id=user.worker.id, work_date=today_date
    ).first()
    if existing and existing.check_in_at:
        return jsonify({"msg": "今日已经签到，无需重复操作"}), 400

    now = datetime.now()
    position = assignment.position
    status = attendance_service.judge_status(now, None, position)

    if existing is None:
        existing = Attendance(
            worker_id=user.worker.id,
            position_id=position.id,
            work_date=today_date,
        )
        db.session.add(existing)

    existing.check_in_at = now
    existing.status = status
    existing.check_in_lat = payload.get("lat")
    existing.check_in_lng = payload.get("lng")
    existing.check_in_photo = payload.get("photo", "")
    existing.remark = payload.get("remark", "")
    db.session.commit()

    return jsonify({
        "msg": "签到成功",
        "record": existing.to_dict(),
        "notice": "已记录迟到" if status == AttendanceStatus.LATE else "",
    })


@attendance_bp.post("/check-out")
@staff_required
def check_out():
    user = current_user()
    if user.worker is None:
        return jsonify({"msg": "当前账号没有绑定公益岗人员档案"}), 400

    payload = request.get_json(silent=True) or {}
    today_date = date.today()
    record = Attendance.query.filter_by(
        worker_id=user.worker.id, work_date=today_date
    ).first()

    if record is None or record.check_in_at is None:
        return jsonify({"msg": "今日尚未签到，不能签退"}), 400
    if record.check_out_at is not None:
        return jsonify({"msg": "今日已经签退"}), 400

    now = datetime.now()
    position = record.position or _today_assignment(user.worker.id).position

    record.check_out_at = now
    record.work_minutes = attendance_service.calc_minutes(record.check_in_at, now)
    record.check_out_photo = payload.get("photo", "")

    if record.status != AttendanceStatus.LATE:
        record.status = attendance_service.judge_status(
            record.check_in_at, now, position
        )

    db.session.commit()

    warning = ""
    if record.work_minutes < (position.min_minutes or 0):
        warning = f"本次工时 {record.work_minutes} 分钟，低于岗位要求的 {position.min_minutes} 分钟"

    return jsonify({"msg": "签退成功", "record": record.to_dict(), "notice": warning})


@attendance_bp.get("/records")
@staff_required
def records():
    user = current_user()
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    status = request.args.get("status")
    worker_id = request.args.get("worker_id", type=int)

    start, end = __import__("app.security", fromlist=["month_range"]).month_range(month)

    query = Attendance.query.filter(
        Attendance.work_date >= start, Attendance.work_date <= end
    )

    if user.role == Role.WORKER and user.worker:
        query = query.filter(Attendance.worker_id == user.worker.id)
    elif user.role == Role.SUPERVISOR and user.village_id:
        query = query.join(Position, Attendance.position_id == Position.id).filter(
            Position.village_id == user.village_id
        )
    elif worker_id:
        query = query.filter(Attendance.worker_id == worker_id)

    if status:
        query = query.filter(Attendance.status == status)

    rows = query.order_by(Attendance.work_date.desc()).limit(400).all()
    return jsonify({"month": month, "total": len(rows),
                    "rows": [row.to_dict() for row in rows]})


@attendance_bp.get("/calendar")
@staff_required
def calendar():
    """返回当月每日考勤状态，用于前端日历展示。"""
    user = current_user()
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    start, end = __import__("app.security", fromlist=["month_range"]).month_range(month)

    query = Attendance.query.filter(
        Attendance.work_date >= start, Attendance.work_date <= end
    )
    if user.worker:
        query = query.filter(Attendance.worker_id == user.worker.id)

    rows = query.all()
    by_day = {
        row.work_date.isoformat(): {
            "status": row.status,
            "status_label": row.status_label if hasattr(row, "status_label") else row.status,
            "minutes": row.work_minutes,
        }
        for row in rows
    }
    return jsonify({"month": month, "days": by_day})


@attendance_bp.post("/review/<int:record_id>")
@manager_required
def review(record_id):
    record = db.session.get(Attendance, record_id)
    if record is None:
        return jsonify({"msg": "考勤记录不存在"}), 404

    payload = request.get_json(silent=True) or {}
    action = payload.get("action", "pass")
    user = current_user()

    record.review_status = (
        ReviewStatus.PASSED if action == "pass" else ReviewStatus.REJECTED
    )
    record.review_by = user.id
    record.review_note = payload.get("note", "")
    db.session.commit()
    return jsonify({"msg": "已审核", "record": record.to_dict()})


@attendance_bp.post("/batch-review")
@manager_required
def batch_review():
    payload = request.get_json(silent=True) or {}
    ids = payload.get("ids") or []
    action = payload.get("action", "pass")
    note = payload.get("note", "")
    user = current_user()

    target_status = ReviewStatus.PASSED if action == "pass" else ReviewStatus.REJECTED
    updated = 0
    for record_id in ids:
        record = db.session.get(Attendance, int(record_id))
        if record is None:
            continue
        record.review_status = target_status
        record.review_by = user.id
        record.review_note = note
        updated += 1

    db.session.commit()
    return jsonify({"msg": f"已处理 {updated} 条记录", "count": updated})


@attendance_bp.post("/manual")
@manager_required
def manual_record():
    """为缺勤或漏签的情况补录考勤。"""
    payload = request.get_json(silent=True) or {}
    worker_id = payload.get("worker_id")
    work_date = payload.get("work_date")
    status = payload.get("status", AttendanceStatus.ABSENT)

    if not worker_id or not work_date:
        return jsonify({"msg": "人员与日期不能为空"}), 400

    from ..security import parse_date

    target_date = parse_date(work_date)
    assignment = Assignment.query.filter_by(worker_id=worker_id, status="active").first()
    if assignment is None:
        return jsonify({"msg": "该人员没有在岗岗位"}), 400

    record = Attendance.query.filter_by(
        worker_id=worker_id, work_date=target_date
    ).first()
    if record is None:
        record = Attendance(
            worker_id=worker_id,
            position_id=assignment.position_id,
            work_date=target_date,
        )
        db.session.add(record)

    record.status = status
    record.remark = payload.get("remark", "")
    record.review_status = ReviewStatus.PASSED
    record.review_by = current_user().id
    db.session.commit()
    return jsonify({"msg": "补录完成", "record": record.to_dict()})
