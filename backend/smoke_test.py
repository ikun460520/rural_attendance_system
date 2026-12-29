"""后端接口冒烟测试。"""

import json
import os
import sys

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
VENDOR_DIR = os.path.join(BASE_DIR, "vendor")
if os.path.isdir(VENDOR_DIR):
    sys.path.insert(0, VENDOR_DIR)
sys.path.insert(0, BASE_DIR)

from app import create_app

app = create_app()
app.config["TESTING"] = True

results = []


def check(label, resp, expect=(200, 201)):
    status = resp.status_code
    ok = status in expect
    results.append((ok, label, status))
    payload = ""
    try:
        data = resp.get_json()
        if isinstance(data, dict):
            payload = list(data.keys())[:5]
        elif isinstance(data, list):
            payload = f"list[{len(data)}]"
    except Exception:
        payload = "non-json"
    print(f"{'OK ' if ok else 'ERR'} {status:>3}  {label:<44} {payload}")
    return resp


with app.app_context():
    client = app.test_client()

    print("=== 认证 ===")
    r = check("POST /api/auth/login  admin", client.post(
        "/api/auth/login", json={"username": "admin", "password": "admin123"}))
    admin_token = r.get_json()["token"]

    r = check("POST /api/auth/login  supervisor1", client.post(
        "/api/auth/login", json={"username": "supervisor1", "password": "sup123"}))
    sup_token = r.get_json()["token"]

    r = check("POST /api/auth/login  zhangsan", client.post(
        "/api/auth/login", json={"username": "zhangsan", "password": "123456"}))
    worker_token = r.get_json()["token"]

    check("POST /api/auth/login  错误密码", client.post(
        "/api/auth/login", json={"username": "admin", "password": "x"}), (401,))

    H_ADMIN = {"Authorization": f"Bearer {admin_token}"}
    H_SUP = {"Authorization": f"Bearer {sup_token}"}
    H_WORKER = {"Authorization": f"Bearer {worker_token}"}

    check("GET  /api/auth/me  admin", client.get("/api/auth/me", headers=H_ADMIN))
    check("GET  /api/auth/me  worker", client.get("/api/auth/me", headers=H_WORKER))

    print("\n=== 工作台 ===")
    check("GET  /api/overview/summary  admin", client.get("/api/overview/summary", headers=H_ADMIN))
    check("GET  /api/overview/summary  worker", client.get("/api/overview/summary", headers=H_WORKER))
    check("GET  /api/overview/todo", client.get("/api/overview/todo", headers=H_SUP))

    print("\n=== 岗位与村 ===")
    check("GET  /api/positions/villages", client.get("/api/positions/villages", headers=H_ADMIN))
    r = check("GET  /api/positions", client.get("/api/positions", headers=H_ADMIN))
    check("POST /api/positions  非管理员被拒", client.post(
        "/api/positions", json={"name": "x", "code": "X1", "village_id": 1},
        headers=H_SUP), (403,))
    check("GET  /api/positions/assignments", client.get("/api/positions/assignments", headers=H_SUP))

    print("\n=== 人员档案 ===")
    check("GET  /api/workers  admin", client.get("/api/workers", headers=H_ADMIN))
    check("GET  /api/workers  worker 只看自己", client.get("/api/workers", headers=H_WORKER))
    import time as _time
    suffix = str(int(_time.time()))[-6:]
    check("POST /api/workers  新增", client.post("/api/workers", json={
        "username": f"ceshi{suffix}", "real_name": "测试人员",
        "id_card": f"15250119680101{suffix[-4:]}",
        "village_id": 1, "gender": "男", "household_size": 3,
        "poverty_type": "脱贫户", "password": "123456",
    }, headers=H_SUP))

    print("\n=== 考勤 ===")
    # 演示数据已包含今日记录，这里先清掉以便验证签到流程
    from datetime import date as _date

    from app.extensions import db as _db
    from app.models import Attendance as _Attendance, User as _User

    worker = _User.query.filter_by(username="zhangsan").first().worker
    _Attendance.query.filter_by(worker_id=worker.id, work_date=_date.today()).delete()
    _db.session.commit()

    check("GET  /api/attendance/today  worker", client.get("/api/attendance/today", headers=H_WORKER))
    check("POST /api/attendance/check-in", client.post("/api/attendance/check-in", json={
        "lat": 38.12, "lng": 111.45, "remark": "正常上岗"
    }, headers=H_WORKER))
    check("POST /api/attendance/check-in  重复签到", client.post(
        "/api/attendance/check-in", json={}, headers=H_WORKER), (400,))
    check("POST /api/attendance/check-out", client.post(
        "/api/attendance/check-out", json={"photo": ""}, headers=H_WORKER))
    check("GET  /api/attendance/calendar", client.get("/api/attendance/calendar", headers=H_WORKER))
    r = check("GET  /api/attendance/records", client.get("/api/attendance/records", headers=H_SUP))
    rows = r.get_json()["rows"]
    if rows:
        rid = rows[0]["id"]
        check("POST /api/attendance/review", client.post(
            f"/api/attendance/review/{rid}", json={"action": "pass", "note": "核实无误"},
            headers=H_SUP))
        check("POST /api/attendance/batch-review", client.post(
            "/api/attendance/batch-review", json={"ids": [x["id"] for x in rows[:3]],
                                                  "action": "pass"}, headers=H_SUP))

    print("\n=== 请假 ===")
    check("GET  /api/leave  worker", client.get("/api/leave", headers=H_WORKER))
    check("POST /api/leave  提交", client.post("/api/leave", json={
        "start_date": "2026-10-28", "end_date": "2026-10-29", "reason": "家中农忙"
    }, headers=H_WORKER))
    r = check("GET  /api/leave  supervisor", client.get("/api/leave", headers=H_SUP))
    pending = [x for x in r.get_json() if x["status"] == "pending"]
    if pending:
        check("POST /api/leave/review", client.post(
            f"/api/leave/{pending[0]['id']}/review", json={"action": "approve", "note": "同意"},
            headers=H_SUP))

    print("\n=== 补贴 ===")
    month = __import__("datetime").date.today().strftime("%Y-%m")
    check("POST /api/subsidy/calculate", client.post(
        "/api/subsidy/calculate", json={"month": month}, headers=H_SUP))
    check("POST /api/subsidy/submit", client.post(
        "/api/subsidy/submit", json={"month": month}, headers=H_SUP))
    r = check("GET  /api/subsidy", client.get(f"/api/subsidy?month={month}", headers=H_SUP))
    body = r.get_json()
    print(f"     本月合计 {body['total']} 元，{body['count']} 条")
    submitted = [x for x in body["rows"] if x["status"] == "submitted"]
    if submitted:
        check("POST /api/subsidy/review  审批通过", client.post(
            f"/api/subsidy/review/{submitted[0]['id']}",
            json={"action": "approve", "note": "核对无误"}, headers=H_SUP))
        check("GET  /api/subsidy/<id>/logs", client.get(
            f"/api/subsidy/{submitted[0]['id']}/logs", headers=H_SUP))
    check("GET  /api/subsidy/summary", client.get(
        f"/api/subsidy/summary?month={month}", headers=H_SUP))

    print("\n=== 报表 ===")
    check("GET  /api/reports/attendance", client.get(
        f"/api/reports/attendance?month={month}", headers=H_SUP))
    check("GET  /api/reports/subsidy", client.get(
        f"/api/reports/subsidy?month={month}", headers=H_SUP))
    check("GET  /api/reports/status", client.get(
        f"/api/reports/status?month={month}", headers=H_SUP))
    check("GET  /api/reports/trend", client.get("/api/reports/trend", headers=H_SUP))

    print("\n=== 公告 ===")
    check("GET  /api/notices", client.get("/api/notices", headers=H_WORKER))
    check("POST /api/notices  管理员", client.post("/api/notices", json={
        "title": "测试公告", "content": "这是测试内容", "level": "普通"
    }, headers=H_ADMIN))

    print("\n=== 权限校验 ===")
    check("GET  /api/positions 无 token", client.get("/api/positions"), (401,))
    check("POST /api/subsidy/calculate  worker", client.post(
        "/api/subsidy/calculate", json={"month": month}, headers=H_WORKER), (403,))

passed = len([x for x in results if x[0]])
print("\n" + "=" * 60)
print(f"合计 {len(results)} 项，通过 {passed} 项，失败 {len(results) - passed} 项")
for ok, label, status in results:
    if not ok:
        print(f"  失败：{label} -> {status}")
