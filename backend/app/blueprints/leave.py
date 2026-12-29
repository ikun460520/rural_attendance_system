"""请假申请与审批接口。"""

from datetime import datetime

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import Attendance, AttendanceStatus, LeaveRequest, Role, Worker
from ..security import current_user, manager_required, parse_date, staff_required

leave_bp = Blueprint("leave", __name__)


@leave_bp.get("")
@staff_required
def list_leaves():
    user = current_user()
    status = request.args.get("status")

    query = LeaveRequest.query
    if user.role == Role.WORKER and user.worker:
        query = query.filter_by(worker_id=user.worker.id)
    if status:
        query = query.filter_by(status=status)

    rows = query.order_by(LeaveRequest.id.desc()).limit(200).all()
    return jsonify([row.to_dict() for row in rows])


@leave_bp.post("")
@staff_required
def create_leave():
    user = current_user()
    payload = request.get_json(silent=True) or {}

    worker = user.worker
    if worker is None:
        return jsonify({"msg": "当前账号没有绑定公益岗人员档案"}), 400

    start = parse_date(payload.get("start_date"))
    end = parse_date(payload.get("end_date")) or start
    reason = (payload.get("reason") or "").strip()

    if start is None:
        return jsonify({"msg": "请假开始日期不能为空"}), 400
    if end < start:
        return jsonify({"msg": "结束日期不能早于开始日期"}), 400
    if not reason:
        return jsonify({"msg": "请假事由不能为空"}), 400

    days = (end - start).days + 1
    record = LeaveRequest(
        worker_id=worker.id,
        start_date=start,
        end_date=end,
        days=days,
        reason=reason,
    )
    db.session.add(record)
    db.session.commit()
    return jsonify(record.to_dict()), 201


@leave_bp.post("/<int:leave_id>/review")
@manager_required
def review_leave(leave_id):
    record = db.session.get(LeaveRequest, leave_id)
    if record is None:
        return jsonify({"msg": "请假记录不存在"}), 404
    if record.status != "pending":
        return jsonify({"msg": "该申请已经处理过"}), 400

    payload = request.get_json(silent=True) or {}
    approved = payload.get("action", "approve") == "approve"
    user = current_user()

    record.status = "approved" if approved else "rejected"
    record.reviewer_id = user.id
    record.review_note = payload.get("note", "")
    record.reviewed_at = datetime.now()

    if approved:
        assignment = record.worker.active_assignment
        if assignment:
            current = record.start_date
            while current <= record.end_date:
                item = Attendance.query.filter_by(
                    worker_id=record.worker_id, work_date=current
                ).first()
                if item is None:
                    item = Attendance(
                        worker_id=record.worker_id,
                        position_id=assignment.position_id,
                        work_date=current,
                    )
                    db.session.add(item)
                item.status = AttendanceStatus.LEAVE
                item.remark = f"请假：{record.reason}"
                current = current.replace(day=current.day) if False else current
                from datetime import timedelta

                current = current + timedelta(days=1)

    db.session.commit()
    return jsonify({"msg": "已处理", "record": record.to_dict()})
