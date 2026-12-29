"""通知公告接口。"""

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import Notice
from ..security import admin_required, current_user, staff_required

notices_bp = Blueprint("notices", __name__)


@notices_bp.get("")
@staff_required
def list_notices():
    rows = Notice.query.order_by(Notice.id.desc()).limit(50).all()
    return jsonify([row.to_dict() for row in rows])


@notices_bp.post("")
@admin_required
def create_notice():
    payload = request.get_json(silent=True) or {}
    title = (payload.get("title") or "").strip()
    content = (payload.get("content") or "").strip()
    if not title or not content:
        return jsonify({"msg": "标题与内容不能为空"}), 400

    notice = Notice(
        title=title,
        content=content,
        level=payload.get("level", "普通"),
        author_id=current_user().id,
    )
    db.session.add(notice)
    db.session.commit()
    return jsonify(notice.to_dict()), 201


@notices_bp.delete("/<int:notice_id>")
@admin_required
def delete_notice(notice_id):
    notice = db.session.get(Notice, notice_id)
    if notice is None:
        return jsonify({"msg": "公告不存在"}), 404
    db.session.delete(notice)
    db.session.commit()
    return jsonify({"msg": "已删除"})
