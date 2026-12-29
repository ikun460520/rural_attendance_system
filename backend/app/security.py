"""权限校验与通用请求辅助。"""

from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from .extensions import db
from .models import Role, User


def current_user() -> User | None:
    identity = get_jwt_identity()
    if identity is None:
        return None
    return db.session.get(User, int(identity))


def role_required(*roles):
    """要求当前登录账号属于指定角色。"""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = current_user()
            if user is None or not user.enabled:
                return jsonify({"msg": "账号不存在或已停用"}), 401
            if roles and user.role not in roles:
                return jsonify({"msg": "没有操作权限"}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def admin_required(fn):
    return role_required(Role.ADMIN)(fn)


def manager_required(fn):
    """管理员与村级专干都可以执行。"""
    return role_required(Role.ADMIN, Role.SUPERVISOR)(fn)


def staff_required(fn):
    """任意已登录且启用的账号。"""
    return role_required()(fn)


def parse_date(value, default=None):
    from datetime import date, datetime

    if not value:
        return default
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except ValueError:
        return default


def month_range(month: str):
    """把 YYYY-MM 转成该月首末日。"""
    from calendar import monthrange
    from datetime import date

    year, mon = (int(x) for x in month.split("-"))
    return date(year, mon, 1), date(year, mon, monthrange(year, mon)[1])
