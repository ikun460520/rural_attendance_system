"""公益岗人员档案接口。"""

from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from ..extensions import db
from ..models import Assignment, Role, User, Worker
from ..security import admin_required, current_user, manager_required, staff_required

workers_bp = Blueprint("workers", __name__)


@workers_bp.get("")
@staff_required
def list_workers():
    user = current_user()
    keyword = (request.args.get("q") or "").strip()
    village_id = request.args.get("village_id", type=int)

    query = Worker.query.join(User, Worker.user_id == User.id)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(or_(User.real_name.like(like), Worker.id_card.like(like)))
    if village_id:
        query = query.filter(Worker.village_id == village_id)
    if user.role == Role.SUPERVISOR and user.village_id:
        query = query.filter(Worker.village_id == user.village_id)
    if user.role == Role.WORKER and user.worker:
        query = query.filter(Worker.id == user.worker.id)

    rows = query.order_by(Worker.id.desc()).all()
    return jsonify([row.to_dict() for row in rows])


@workers_bp.post("")
@manager_required
def create_worker():
    payload = request.get_json(silent=True) or {}
    username = (payload.get("username") or "").strip()
    real_name = (payload.get("real_name") or "").strip()
    id_card = (payload.get("id_card") or "").strip()

    if not username or not real_name:
        return jsonify({"msg": "登录账号与姓名不能为空"}), 400
    if len(id_card) not in (15, 18):
        return jsonify({"msg": "身份证号应为 15 位或 18 位"}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({"msg": "登录账号已存在"}), 400
    if Worker.query.filter_by(id_card=id_card).first():
        return jsonify({"msg": "该身份证号已登记"}), 400

    from ..security import parse_date

    user = User(
        username=username,
        real_name=real_name,
        role=Role.WORKER,
        phone=payload.get("phone", ""),
        village_id=payload.get("village_id"),
    )
    user.set_password(payload.get("password") or "123456")
    db.session.add(user)
    db.session.flush()

    worker = Worker(
        user_id=user.id,
        village_id=payload.get("village_id") or user.village_id,
        id_card=id_card,
        gender=payload.get("gender", "男"),
        birth_date=parse_date(payload.get("birth_date")),
        household_size=int(payload.get("household_size") or 1),
        poverty_type=payload.get("poverty_type", "一般户"),
        bank_account=payload.get("bank_account", ""),
        bank_name=payload.get("bank_name", ""),
        remark=payload.get("remark", ""),
    )
    db.session.add(worker)
    db.session.commit()

    position_id = payload.get("position_id")
    if position_id:
        assignment = Assignment(worker_id=worker.id, position_id=position_id, status="active")
        db.session.add(assignment)
        db.session.commit()

    return jsonify(worker.to_dict()), 201


@workers_bp.put("/<int:worker_id>")
@manager_required
def update_worker(worker_id):
    worker = db.session.get(Worker, worker_id)
    if worker is None:
        return jsonify({"msg": "人员不存在"}), 404

    payload = request.get_json(silent=True) or {}
    for field in ("gender", "household_size", "poverty_type",
                  "bank_account", "bank_name", "remark", "village_id"):
        if field in payload:
            setattr(worker, field, payload[field])

    if payload.get("real_name"):
        worker.user.real_name = payload["real_name"]
    if payload.get("phone") is not None:
        worker.user.phone = payload["phone"]
    if payload.get("password"):
        worker.user.set_password(payload["password"])
    if payload.get("enabled") is not None:
        worker.user.enabled = bool(payload["enabled"])

    db.session.commit()
    return jsonify(worker.to_dict())


@workers_bp.delete("/<int:worker_id>")
@admin_required
def delete_worker(worker_id):
    worker = db.session.get(Worker, worker_id)
    if worker is None:
        return jsonify({"msg": "人员不存在"}), 404
    if Assignment.query.filter_by(worker_id=worker_id, status="active").count():
        return jsonify({"msg": "该人员仍在岗，请先解除岗位"}), 400

    user = worker.user
    db.session.delete(worker)
    if user:
        db.session.delete(user)
    db.session.commit()
    return jsonify({"msg": "已删除"})
