"""补贴核算、审批与发放接口。"""

from datetime import date, datetime

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import Role, Subsidy, SubsidyLog, SubsidyStatus
from ..security import current_user, manager_required, staff_required
from ..services import subsidy_service

subsidy_bp = Blueprint("subsidy", __name__)


@subsidy_bp.get("")
@staff_required
def list_subsidies():
    user = current_user()
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    status = request.args.get("status")

    query = Subsidy.query.filter_by(month=month)
    if user.role == Role.WORKER and user.worker:
        query = query.filter_by(worker_id=user.worker.id)
    if status:
        query = query.filter_by(status=status)

    rows = query.order_by(Subsidy.id.desc()).all()
    total = round(sum(row.amount or 0 for row in rows), 2)
    return jsonify({"month": month, "total": total, "count": len(rows),
                    "rows": [row.to_dict() for row in rows]})


@subsidy_bp.post("/calculate")
@manager_required
def calculate():
    payload = request.get_json(silent=True) or {}
    month = payload.get("month") or date.today().strftime("%Y-%m")

    created, updated = subsidy_service.recalculate(month)
    db.session.commit()

    return jsonify({
        "msg": f"核算完成，新增 {created} 条，更新 {updated} 条",
        "created": created,
        "updated": updated,
        "month": month,
    })


@subsidy_bp.post("/submit")
@manager_required
def submit():
    payload = request.get_json(silent=True) or {}
    month = payload.get("month") or date.today().strftime("%Y-%m")
    user = current_user()

    rows = Subsidy.query.filter_by(month=month, status=SubsidyStatus.DRAFT).all()
    for row in rows:
        row.status = SubsidyStatus.SUBMITTED
        db.session.add(SubsidyLog(
            subsidy_id=row.id,
            action="submit",
            operator_id=user.id,
            note="提交审批",
        ))

    db.session.commit()
    return jsonify({"msg": f"已提交 {len(rows)} 条补贴记录", "count": len(rows)})


@subsidy_bp.post("/review/<int:subsidy_id>")
@manager_required
def review(subsidy_id):
    record = db.session.get(Subsidy, subsidy_id)
    if record is None:
        return jsonify({"msg": "补贴记录不存在"}), 404
    if record.status not in (SubsidyStatus.SUBMITTED, SubsidyStatus.APPROVED):
        return jsonify({"msg": "当前状态不允许审批"}), 400

    payload = request.get_json(silent=True) or {}
    action = payload.get("action", "approve")
    note = payload.get("note", "")
    user = current_user()

    if action == "approve":
        record.status = SubsidyStatus.APPROVED
        record.approver_id = user.id
        record.approved_at = datetime.now()
        record.note = note
        log_action = "approve"
    elif action == "reject":
        record.status = SubsidyStatus.REJECTED
        record.approver_id = user.id
        record.approved_at = datetime.now()
        record.note = note
        log_action = "reject"
    elif action == "pay":
        if record.status != SubsidyStatus.APPROVED:
            return jsonify({"msg": "只有已审批的补贴才能标记发放"}), 400
        record.status = SubsidyStatus.PAID
        record.approved_at = datetime.now()
        log_action = "pay"
    else:
        return jsonify({"msg": "未知操作"}), 400

    db.session.add(SubsidyLog(
        subsidy_id=record.id, action=log_action, operator_id=user.id, note=note
    ))
    db.session.commit()
    return jsonify({"msg": "处理完成", "record": record.to_dict()})


@subsidy_bp.post("/batch-review")
@manager_required
def batch_review():
    payload = request.get_json(silent=True) or {}
    ids = payload.get("ids") or []
    action = payload.get("action", "approve")
    note = payload.get("note", "")
    user = current_user()

    handled = 0
    for subsidy_id in ids:
        record = db.session.get(Subsidy, int(subsidy_id))
        if record is None:
            continue
        if action == "approve" and record.status == SubsidyStatus.SUBMITTED:
            record.status = SubsidyStatus.APPROVED
        elif action == "reject" and record.status == SubsidyStatus.SUBMITTED:
            record.status = SubsidyStatus.REJECTED
        elif action == "pay" and record.status == SubsidyStatus.APPROVED:
            record.status = SubsidyStatus.PAID
        else:
            continue

        record.approver_id = user.id
        record.approved_at = datetime.now()
        record.note = note
        db.session.add(SubsidyLog(
            subsidy_id=record.id, action=action, operator_id=user.id, note=note
        ))
        handled += 1

    db.session.commit()
    return jsonify({"msg": f"已处理 {handled} 条", "count": handled})


@subsidy_bp.get("/<int:subsidy_id>/logs")
@staff_required
def logs(subsidy_id):
    record = db.session.get(Subsidy, subsidy_id)
    if record is None:
        return jsonify({"msg": "补贴记录不存在"}), 404
    return jsonify([item.to_dict() for item in record.logs])


@subsidy_bp.get("/summary")
@staff_required
def summary():
    """按状态汇总补贴金额。"""
    user = current_user()
    month = request.args.get("month") or date.today().strftime("%Y-%m")

    query = Subsidy.query.filter_by(month=month)
    if user.role == Role.WORKER and user.worker:
        query = query.filter_by(worker_id=user.worker.id)

    rows = query.all()
    stats = {}
    for row in rows:
        bucket = stats.setdefault(row.status, {"count": 0, "amount": 0.0})
        bucket["count"] += 1
        bucket["amount"] = round(bucket["amount"] + (row.amount or 0), 2)

    return jsonify({"month": month, "stats": stats})
