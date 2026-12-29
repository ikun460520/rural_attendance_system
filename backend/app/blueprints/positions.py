"""岗位管理接口。"""

from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from ..extensions import db
from ..models import Assignment, Position, Village
from ..security import admin_required, manager_required, staff_required

positions_bp = Blueprint("positions", __name__)


@positions_bp.get("")
@staff_required
def list_positions():
    keyword = (request.args.get("q") or "").strip()
    village_id = request.args.get("village_id", type=int)
    status = request.args.get("status")

    query = Position.query
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(or_(Position.name.like(like), Position.code.like(like)))
    if village_id:
        query = query.filter_by(village_id=village_id)
    if status:
        query = query.filter_by(status=status)

    rows = query.order_by(Position.id.desc()).all()
    return jsonify([row.to_dict() for row in rows])


@positions_bp.post("")
@admin_required
def create_position():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    code = (payload.get("code") or "").strip()
    village_id = payload.get("village_id")

    if not name or not code:
        return jsonify({"msg": "岗位名称与岗位编码不能为空"}), 400
    if Position.query.filter_by(code=code).first():
        return jsonify({"msg": "岗位编码已存在"}), 400
    if not village_id or db.session.get(Village, village_id) is None:
        return jsonify({"msg": "所属行政村不存在"}), 400

    position = Position(
        name=name,
        code=code,
        category=payload.get("category", "保洁"),
        village_id=village_id,
        daily_rate=float(payload.get("daily_rate") or 0),
        monthly_cap=float(payload.get("monthly_cap") or 0),
        work_weekdays=payload.get("work_weekdays", "1,2,3,4,5"),
        start_time=payload.get("start_time", "08:00"),
        end_time=payload.get("end_time", "17:00"),
        min_minutes=int(payload.get("min_minutes") or 240),
        quota=int(payload.get("quota") or 5),
        description=payload.get("description", ""),
    )
    db.session.add(position)
    db.session.commit()
    return jsonify(position.to_dict()), 201


@positions_bp.put("/<int:position_id>")
@admin_required
def update_position(position_id):
    position = db.session.get(Position, position_id)
    if position is None:
        return jsonify({"msg": "岗位不存在"}), 404

    payload = request.get_json(silent=True) or {}
    fields = (
        "name", "category", "daily_rate", "monthly_cap", "work_weekdays",
        "start_time", "end_time", "min_minutes", "quota", "status", "description",
    )
    for field in fields:
        if field in payload:
            setattr(position, field, payload[field])
    if payload.get("village_id"):
        position.village_id = payload["village_id"]

    db.session.commit()
    return jsonify(position.to_dict())


@positions_bp.delete("/<int:position_id>")
@admin_required
def delete_position(position_id):
    position = db.session.get(Position, position_id)
    if position is None:
        return jsonify({"msg": "岗位不存在"}), 404
    if Assignment.query.filter_by(position_id=position_id, status="active").count():
        return jsonify({"msg": "该岗位仍有在岗人员，不能删除"}), 400

    db.session.delete(position)
    db.session.commit()
    return jsonify({"msg": "已删除"})


@positions_bp.get("/villages")
@staff_required
def list_villages():
    rows = Village.query.order_by(Village.id).all()
    return jsonify([row.to_dict() for row in rows])


@positions_bp.post("/villages")
@admin_required
def create_village():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    code = (payload.get("code") or "").strip()
    if not name or not code:
        return jsonify({"msg": "村名与编码不能为空"}), 400
    if Village.query.filter_by(code=code).first():
        return jsonify({"msg": "村编码已存在"}), 400

    village = Village(
        name=name,
        code=code,
        township=payload.get("township", ""),
        address=payload.get("address", ""),
        contact=payload.get("contact", ""),
    )
    db.session.add(village)
    db.session.commit()
    return jsonify(village.to_dict()), 201


@positions_bp.get("/assignments")
@manager_required
def list_assignments():
    rows = Assignment.query.order_by(Assignment.id.desc()).all()
    return jsonify([row.to_dict() for row in rows])


@positions_bp.post("/assignments")
@manager_required
def create_assignment():
    payload = request.get_json(silent=True) or {}
    worker_id = payload.get("worker_id")
    position_id = payload.get("position_id")
    if not worker_id or not position_id:
        return jsonify({"msg": "人员与岗位都必须选择"}), 400

    existing = Assignment.query.filter_by(worker_id=worker_id, status="active").first()
    if existing:
        return jsonify({"msg": "该人员已有在岗岗位，请先解除原岗位"}), 400

    position = db.session.get(Position, position_id)
    if position is None:
        return jsonify({"msg": "岗位不存在"}), 404
    if position.occupied >= position.quota:
        return jsonify({"msg": "岗位名额已满"}), 400

    from ..security import parse_date

    assignment = Assignment(
        worker_id=worker_id,
        position_id=position_id,
        start_date=parse_date(payload.get("start_date")) or __import__("datetime").date.today(),
        status="active",
    )
    db.session.add(assignment)
    db.session.commit()
    return jsonify(assignment.to_dict()), 201


@positions_bp.delete("/assignments/<int:assignment_id>")
@manager_required
def remove_assignment(assignment_id):
    assignment = db.session.get(Assignment, assignment_id)
    if assignment is None:
        return jsonify({"msg": "分配记录不存在"}), 404

    from datetime import date

    assignment.status = "ended"
    assignment.end_date = date.today()
    db.session.commit()
    return jsonify({"msg": "已解除岗位"})
