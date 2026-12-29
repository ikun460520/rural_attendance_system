"""登录、当前账号、资料修改、修改密码。"""

import re
from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token

from ..extensions import db
from ..models import Role, User, Village, Worker
from ..security import current_user, staff_required

auth_bp = Blueprint("auth", __name__)

PHONE_RE = re.compile(r"^1[3-9]\d{9}$")


def _pack(user):
    data = user.to_dict()
    if user.worker:
        data["worker"] = user.worker.to_dict()
    return data


@auth_bp.post("/login")
def login():
    payload = request.get_json(silent=True) or {}
    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""

    user = User.query.filter_by(username=username).first()
    if user is None or not user.check_password(password):
        return jsonify({"msg": "账号或密码不正确"}), 401
    if not user.enabled:
        return jsonify({"msg": "账号已停用，请联系乡镇管理员"}), 403

    user.last_login_at = datetime.now()
    db.session.commit()

    token = create_access_token(identity=str(user.id))
    return jsonify({"token": token, "user": user.to_dict()})


@auth_bp.post("/register")
def register():
    """公益岗人员自助注册。

    注册只能生成普通人员账号，管理员与村级专干仍由乡镇统一开号；
    注册成功后同步建立人员档案，岗位由专干在岗位管理中分配。
    """
    payload = request.get_json(silent=True) or {}
    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""
    real_name = (payload.get("real_name") or "").strip()
    phone = (payload.get("phone") or "").strip()
    id_card = (payload.get("id_card") or "").strip().upper()
    village_id = payload.get("village_id")

    if not re.fullmatch(r"[A-Za-z0-9_]{3,20}", username):
        return jsonify({"msg": "登录账号应为 3 到 20 位字母、数字或下划线"}), 400
    if len(password) < 6:
        return jsonify({"msg": "密码长度不能少于 6 位"}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({"msg": "该登录账号已被注册"}), 400
    if len(real_name) < 2:
        return jsonify({"msg": "姓名至少两个字"}), 400
    if phone and not PHONE_RE.match(phone):
        return jsonify({"msg": "联系电话应为 11 位手机号"}), 400
    if not village_id:
        return jsonify({"msg": "请选择所属村"}), 400
    if db.session.get(Village, int(village_id)) is None:
        return jsonify({"msg": "所属村不存在"}), 400
    if len(id_card) not in (15, 18):
        return jsonify({"msg": "身份证号应为 15 位或 18 位"}), 400
    if Worker.query.filter_by(id_card=id_card).first():
        return jsonify({"msg": "该身份证号已经登记过"}), 400

    user = User(
        username=username,
        real_name=real_name,
        role=Role.WORKER,
        phone=phone,
        village_id=int(village_id),
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    db.session.add(Worker(
        user_id=user.id,
        village_id=int(village_id),
        id_card=id_card,
        gender=payload.get("gender", "男"),
    ))
    db.session.commit()

    token = create_access_token(identity=str(user.id))
    return jsonify({"msg": "注册成功", "token": token, "user": user.to_dict()}), 201


@auth_bp.get("/villages")
def public_villages():
    """注册页使用，只返回村名，不需要登录。"""
    rows = Village.query.order_by(Village.id).all()
    return jsonify([{"id": row.id, "name": row.name} for row in rows])


@auth_bp.get("/me")
@staff_required
def me():
    return jsonify(_pack(current_user()))


@auth_bp.put("/profile")
@staff_required
def update_profile():
    """修改本人资料。

    姓名、联系电话、备注由本人维护；所属村仅管理岗可调整；
    身份证号、性别、困难类型属于认定内容，仍由管理员维护。
    """
    payload = request.get_json(silent=True) or {}
    user = current_user()

    phone = payload.get("phone")
    if phone is not None:
        phone = str(phone).strip()
        if phone and not PHONE_RE.match(phone):
            return jsonify({"msg": "联系电话应为 11 位手机号"}), 400
        user.phone = phone

    if payload.get("real_name") is not None:
        real_name = str(payload["real_name"]).strip()
        if len(real_name) < 2:
            return jsonify({"msg": "姓名至少两个字"}), 400
        if len(real_name) > 20:
            return jsonify({"msg": "姓名不能超过 20 个字"}), 400
        user.real_name = real_name

    if payload.get("village_id") is not None and user.role in (Role.ADMIN, Role.SUPERVISOR):
        try:
            village_id = int(payload["village_id"])
        except (TypeError, ValueError):
            return jsonify({"msg": "所属村参数不合法"}), 400
        if db.session.get(Village, village_id) is None:
            return jsonify({"msg": "所属村不存在"}), 400
        user.village_id = village_id

    worker = user.worker
    if worker is not None:
        if payload.get("household_size") is not None:
            try:
                size = int(payload["household_size"])
            except (TypeError, ValueError):
                return jsonify({"msg": "家庭人口必须是整数"}), 400
            if not 1 <= size <= 20:
                return jsonify({"msg": "家庭人口应在 1 到 20 之间"}), 400
            worker.household_size = size

        if payload.get("bank_account") is not None:
            account = re.sub(r"\s", "", str(payload["bank_account"]))
            if account and not account.isdigit():
                return jsonify({"msg": "银行卡号只能是数字"}), 400
            if account and not 12 <= len(account) <= 21:
                return jsonify({"msg": "银行卡号长度应为 12 到 21 位"}), 400
            worker.bank_account = account

        if payload.get("bank_name") is not None:
            worker.bank_name = str(payload["bank_name"]).strip()

        if payload.get("remark") is not None:
            worker.remark = str(payload["remark"]).strip()[:200]

    db.session.commit()
    return jsonify({"msg": "资料已保存", **_pack(user)})


@auth_bp.post("/password")
@staff_required
def change_password():
    payload = request.get_json(silent=True) or {}
    old = payload.get("old_password") or ""
    new = payload.get("new_password") or ""

    user = current_user()
    if not user.check_password(old):
        return jsonify({"msg": "原密码不正确"}), 400
    if len(new) < 6:
        return jsonify({"msg": "新密码长度不能少于 6 位"}), 400
    if new == old:
        return jsonify({"msg": "新密码不能与原密码相同"}), 400

    user.set_password(new)
    db.session.commit()
    return jsonify({"msg": "密码已更新"})
