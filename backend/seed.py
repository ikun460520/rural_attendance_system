"""演示数据生成脚本。"""

import os
import random
import sys
from datetime import date, datetime, time, timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
VENDOR_DIR = os.path.join(BASE_DIR, "vendor")
if os.path.isdir(VENDOR_DIR):
    sys.path.insert(0, VENDOR_DIR)
sys.path.insert(0, BASE_DIR)

from app import create_app
from app.extensions import db
from app.models import (
    Assignment,
    Attendance,
    AttendanceStatus,
    LeaveRequest,
    Notice,
    Position,
    Role,
    Subsidy,
    SubsidyLog,
    SubsidyStatus,
    User,
    Village,
    Worker,
)
from app.services import attendance_service

RNG = random.Random(20261022)


def seed_villages():
    data = [
        ("李家沟村", "V001", "青石镇", "青石镇李家沟村 1 号", "李建国"),
        ("柳树湾村", "V002", "青石镇", "青石镇柳树湾村 8 号", "柳长顺"),
        ("石桥村", "V003", "青石镇", "青石镇石桥村 15 号", "石永福"),
    ]
    villages = []
    for name, code, township, address, contact in data:
        village = Village(name=name, code=code, township=township,
                          address=address, contact=contact)
        db.session.add(village)
        villages.append(village)
    db.session.commit()
    return villages


def seed_accounts(villages):
    admin = User(username="admin", real_name="周文斌", role=Role.ADMIN,
                 phone="13804710001", village_id=villages[0].id)
    admin.set_password("admin123")
    db.session.add(admin)

    supervisors = []
    for index, name in enumerate(("刘海燕", "王春生")):
        user = User(username=f"supervisor{index + 1}", real_name=name,
                    role=Role.SUPERVISOR, phone=f"1390471000{index + 2}",
                    village_id=villages[index].id)
        user.set_password("sup123")
        db.session.add(user)
        supervisors.append(user)

    db.session.commit()
    return admin, supervisors


def seed_positions(villages):
    data = [
        ("村道保洁员", "P001", "保洁", 0, 80, 2080, "1,2,3,4,5,6", "07:30", "11:30", 240, 4,
         "负责村内主干道及两侧的日常清扫与垃圾清运"),
        ("河道巡护员", "P002", "巡护", 0, 90, 2340, "1,2,3,4,5", "08:00", "12:00", 240, 3,
         "负责河道沿线巡查，发现倾倒垃圾和排污及时上报"),
        ("绿化养护员", "P003", "绿化", 1, 85, 2210, "1,2,3,4,5", "08:00", "12:00", 240, 3,
         "负责村口绿化带与广场花木的修剪、浇水和除草"),
        ("治安巡逻员", "P004", "治安", 1, 100, 2600, "1,2,3,4,5,6,7", "19:00", "22:00", 180, 2,
         "负责夜间村内治安巡逻，配合派出所开展联防"),
        ("幸福院助老员", "P005", "助老", 2, 95, 2470, "1,2,3,4,5", "09:00", "13:00", 240, 3,
         "负责幸福院老人的日常照料、送餐和陪伴"),
        ("文化广场管护员", "P006", "管护", 2, 75, 1950, "1,2,3,4,5,6", "06:30", "10:30", 240, 2,
         "负责文化广场健身器材的日常保洁与秩序维护"),
    ]
    positions = []
    for (name, code, category, village_index, rate, cap, weekdays,
         start, end, minutes, quota, desc) in data:
        position = Position(
            name=name, code=code, category=category,
            village_id=villages[village_index].id,
            daily_rate=rate, monthly_cap=cap, work_weekdays=weekdays,
            start_time=start, end_time=end, min_minutes=minutes,
            quota=quota, description=desc,
        )
        db.session.add(position)
        positions.append(position)
    db.session.commit()
    return positions


WORKERS = [
    ("zhangsan", "张德旺", 0, "男", "1968-03-12", 4, "脱贫户", "1,2,3,4,5,6"),
    ("lisi", "李秀兰", 0, "女", "1971-07-25", 3, "低保户", "1,2,3,4,5"),
    ("wangwu", "王有田", 0, "男", "1965-11-08", 5, "脱贫户", "1,2,3,4,5"),
    ("zhaoliu", "赵金凤", 1, "女", "1973-02-19", 3, "脱贫户", "1,2,3,4,5"),
    ("sunqi", "孙长海", 1, "男", "1966-09-30", 4, "一般户", "1,2,3,4,5,6"),
    ("zhouba", "周玉梅", 1, "女", "1975-05-06", 3, "低保户", "1,2,3,4,5"),
    ("wujiu", "吴守业", 2, "男", "1969-12-14", 2, "脱贫户", "1,2,3,4,5"),
    ("zhengshi", "郑桂芳", 2, "女", "1977-08-21", 3, "一般户", "1,2,3,4,5,6"),
]


def seed_workers(villages, positions):
    workers = []
    for username, name, village_index, gender, birth, members, poverty, weekdays in WORKERS:
        user = User(username=username, real_name=name, role=Role.WORKER,
                    phone=f"1370471{RNG.randint(1000, 9999)}",
                    village_id=villages[village_index].id)
        user.set_password("123456")
        db.session.add(user)
        db.session.flush()

        id_card = f"1525{RNG.randint(10, 99)}{birth.replace('-', '')}{RNG.randint(1000, 9999)}"
        worker = Worker(
            user_id=user.id,
            village_id=villages[village_index].id,
            id_card=id_card[:18],
            gender=gender,
            birth_date=date.fromisoformat(birth),
            household_size=members,
            poverty_type=poverty,
            bank_account=f"6228{RNG.randint(10 ** 11, 10 ** 12 - 1)}",
            bank_name="中国农业银行青石镇支行",
        )
        db.session.add(worker)
        db.session.flush()
        workers.append(worker)

        position = positions[(len(workers) - 1) % len(positions)]
        assignment = Assignment(
            worker_id=worker.id,
            position_id=position.id,
            start_date=date.today() - timedelta(days=120),
            status="active",
        )
        db.session.add(assignment)

    db.session.commit()
    return workers


def seed_attendance(workers):
    """生成最近三个月的考勤记录。"""
    today = date.today()
    months = []
    for offset in (2, 1, 0):
        year = today.year
        month = today.month - offset
        while month <= 0:
            month += 12
            year -= 1
        months.append((year, month))

    for worker in workers:
        assignment = worker.active_assignment
        if assignment is None:
            continue
        position = assignment.position

        for year, month in months:
            days = attendance_service.month_days(f"{year}-{month:02d}")
            for day in days:
                if day > today:
                    continue
                if not attendance_service.should_work(position, day):
                    continue
                if RNG.random() < 0.06:
                    continue

                start_clock = time(*map(int, position.start_time.split(":")))
                end_clock = time(*map(int, position.end_time.split(":")))

                late_shift = RNG.choice([-8, -3, 0, 0, 0, 2, 5, 14, 21])
                early_shift = RNG.choice([-18, -12, -4, 0, 0, 0, 3, 9])

                check_in = datetime.combine(day, start_clock) + timedelta(minutes=late_shift)
                check_out = datetime.combine(day, end_clock) + timedelta(minutes=early_shift)
                if check_out <= check_in:
                    check_out = check_in + timedelta(minutes=position.min_minutes)

                status = attendance_service.judge_status(check_in, check_out, position)
                record = Attendance(
                    worker_id=worker.id,
                    position_id=position.id,
                    work_date=day,
                    check_in_at=check_in,
                    check_out_at=check_out,
                    work_minutes=attendance_service.calc_minutes(check_in, check_out),
                    status=status,
                    review_status="passed",
                    review_by=1,
                )
                db.session.add(record)

    db.session.commit()


def seed_leave(workers):
    """补几条请假记录。"""
    today = date.today()
    data = [
        (0, today - timedelta(days=9), today - timedelta(days=8), "家中老人住院需要照看"),
        (2, today - timedelta(days=5), today - timedelta(days=5), "参加镇里组织的技能培训"),
        (5, today + timedelta(days=3), today + timedelta(days=4), "亲属婚嫁需要外出"),
    ]
    for index, start, end, reason in data:
        if index >= len(workers):
            continue
        days = (end - start).days + 1
        record = LeaveRequest(
            worker_id=workers[index].id,
            start_date=start,
            end_date=end,
            days=days,
            reason=reason,
            status="approved" if index < 2 else "pending",
            reviewer_id=1 if index < 2 else None,
            reviewed_at=datetime.now() if index < 2 else None,
        )
        db.session.add(record)
    db.session.commit()


def seed_subsidy(workers):
    """为已过去两个月生成已发放补贴，当月生成待审批补贴。"""
    today = date.today()
    months = []
    for offset in (2, 1):
        year = today.year
        month = today.month - offset
        while month <= 0:
            month += 12
            year -= 1
        months.append(f"{year}-{month:02d}")

    from app.services.subsidy_service import calculate_for_worker

    for month in months:
        for worker in workers:
            data = calculate_for_worker(worker.id, month)
            if data is None or data["attend_days"] == 0:
                continue
            record = Subsidy(
                worker_id=data["worker_id"],
                position_id=data["position_id"],
                month=month,
                attend_days=data["attend_days"],
                total_minutes=data["total_minutes"],
                daily_rate=data["daily_rate"],
                amount=data["amount"],
                status=SubsidyStatus.PAID,
                approver_id=2,
                approved_at=datetime.now() - timedelta(days=20),
                note="按月核算，银行代发",
            )
            db.session.add(record)
            db.session.flush()
            db.session.add(SubsidyLog(
                subsidy_id=record.id, action="approve", operator_id=2,
                note="考勤与工时核对无误",
            ))
            db.session.add(SubsidyLog(
                subsidy_id=record.id, action="pay", operator_id=1,
                note="已通过银行代发到个人账户",
            ))

    current_month = today.strftime("%Y-%m")
    for worker in workers:
        data = calculate_for_worker(worker.id, current_month)
        if data is None or data["attend_days"] == 0:
            continue
        record = Subsidy(
            worker_id=data["worker_id"],
            position_id=data["position_id"],
            month=current_month,
            attend_days=data["attend_days"],
            total_minutes=data["total_minutes"],
            daily_rate=data["daily_rate"],
            amount=data["amount"],
            status=SubsidyStatus.SUBMITTED,
        )
        db.session.add(record)
        db.session.flush()
        db.session.add(SubsidyLog(
            subsidy_id=record.id, action="submit", operator_id=2,
            note="按本月考勤汇总提交审批",
        ))

    db.session.commit()


def seed_notices():
    data = [
        ("关于做好冬季公益岗位考勤管理的通知",
         "各村公益岗人员须严格按照岗位规定时间签到签退。因雨雪天气无法到岗的，"
         "应提前向村级专干报备并补办请假手续，不得事后补签。", "重要"),
        ("公益岗位补贴发放标准调整说明",
         "自本月起，村道保洁员日补贴标准由 75 元调整为 80 元，月度封顶 2080 元。"
         "调整后的标准在补贴核算时自动生效。", "普通"),
        ("岗位人员安全作业提醒",
         "河道巡护与道路保洁作业时须穿戴反光背心，严禁在机动车道长时间停留。"
         "发现安全隐患应第一时间上报村委会。", "普通"),
    ]
    for title, content, level in data:
        db.session.add(Notice(title=title, content=content, level=level, author_id=1))
    db.session.commit()


def seed_all():
    if User.query.count() > 0:
        raise RuntimeError("数据库中已有数据，请先删除 instance/welfare.db 再初始化")

    villages = seed_villages()
    seed_accounts(villages)
    positions = seed_positions(villages)
    workers = seed_workers(villages, positions)
    seed_attendance(workers)
    seed_leave(workers)
    seed_subsidy(workers)
    seed_notices()

    return {
        "村": len(villages),
        "岗位": len(positions),
        "人员": len(workers),
        "考勤记录": Attendance.query.count(),
        "补贴记录": Subsidy.query.count(),
    }


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db.create_all()
        summary = seed_all()
        print("=" * 52)
        print("演示数据初始化完成")
        print("=" * 52)
        for key, value in summary.items():
            print(f"  {key:<10}{value}")
        print("-" * 52)
        print("  乡镇管理员   admin / admin123")
        print("  村级专干     supervisor1 / sup123")
        print("  公益岗人员   zhangsan / 123456")
        print("=" * 52)
