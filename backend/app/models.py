"""数据模型层。

实体按四类组织：
    基础档案：Village / User / Worker
    岗位管理：Position / Assignment
    考勤管理：Attendance / LeaveRequest
    补贴管理：Subsidy / SubsidyLog / Notice
"""

from datetime import datetime, date

from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


class Role:
    ADMIN = "admin"
    SUPERVISOR = "supervisor"
    WORKER = "worker"

    LABELS = {ADMIN: "乡镇管理员", SUPERVISOR: "村级专干", WORKER: "公益岗人员"}


class AttendanceStatus:
    NORMAL = "normal"
    LATE = "late"
    EARLY = "early"
    ABSENT = "absent"
    LEAVE = "leave"

    LABELS = {
        NORMAL: "正常",
        LATE: "迟到",
        EARLY: "早退",
        ABSENT: "缺勤",
        LEAVE: "请假",
    }
    # 计入补贴的考勤状态
    COUNTABLE = (NORMAL, LATE, EARLY)


class ReviewStatus:
    PENDING = "pending"
    PASSED = "passed"
    REJECTED = "rejected"

    LABELS = {PENDING: "待审核", PASSED: "已通过", REJECTED: "已驳回"}


class SubsidyStatus:
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    PAID = "paid"
    REJECTED = "rejected"

    LABELS = {
        DRAFT: "待提交",
        SUBMITTED: "待审批",
        APPROVED: "已审批",
        PAID: "已发放",
        REJECTED: "已驳回",
    }


class Village(db.Model):
    """行政村档案。"""

    __tablename__ = "village"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    township = db.Column(db.String(60), nullable=False, default="")
    address = db.Column(db.String(200), default="")
    contact = db.Column(db.String(30), default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    positions = db.relationship("Position", back_populates="village")
    workers = db.relationship("Worker", back_populates="village")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "township": self.township,
            "address": self.address,
            "contact": self.contact,
        }


class User(db.Model):
    """登录账号。"""

    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    real_name = db.Column(db.String(50), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=Role.WORKER, index=True)
    phone = db.Column(db.String(20), default="")
    village_id = db.Column(db.Integer, db.ForeignKey("village.id"))
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    last_login_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    village = db.relationship("Village")
    worker = db.relationship("Worker", back_populates="user", uselist=False)

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)

    @property
    def role_label(self):
        return Role.LABELS.get(self.role, self.role)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "real_name": self.real_name,
            "role": self.role,
            "role_label": self.role_label,
            "phone": self.phone,
            "village_id": self.village_id,
            "village_name": self.village.name if self.village else "",
            "enabled": self.enabled,
            "last_login_at": (self.last_login_at.strftime("%Y-%m-%d %H:%M")
                              if self.last_login_at else None),
        }


class Worker(db.Model):
    """公益岗人员档案。"""

    __tablename__ = "worker"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True)
    village_id = db.Column(db.Integer, db.ForeignKey("village.id"), nullable=False)
    id_card = db.Column(db.String(18), unique=True, nullable=False)
    gender = db.Column(db.String(4), default="男")
    birth_date = db.Column(db.Date)
    household_size = db.Column(db.Integer, default=1)
    poverty_type = db.Column(db.String(30), default="一般户")
    bank_account = db.Column(db.String(30), default="")
    bank_name = db.Column(db.String(60), default="")
    remark = db.Column(db.String(200), default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    user = db.relationship("User", back_populates="worker")
    village = db.relationship("Village", back_populates="workers")
    assignments = db.relationship("Assignment", back_populates="worker")
    attendances = db.relationship("Attendance", back_populates="worker")
    leaves = db.relationship("LeaveRequest", back_populates="worker")
    subsidies = db.relationship("Subsidy", back_populates="worker")

    @property
    def active_assignment(self):
        for item in self.assignments:
            if item.status == "active":
                return item
        return None

    def to_dict(self):
        assignment = self.active_assignment
        return {
            "id": self.id,
            "user_id": self.user_id,
            "real_name": self.user.real_name if self.user else "",
            "phone": self.user.phone if self.user else "",
            "id_card": self.id_card,
            "gender": self.gender,
            "birth_date": self.birth_date.isoformat() if self.birth_date else None,
            "household_size": self.household_size,
            "poverty_type": self.poverty_type,
            "bank_account": self.bank_account,
            "bank_name": self.bank_name,
            "village_id": self.village_id,
            "village_name": self.village.name if self.village else "",
            "position_id": assignment.position_id if assignment else None,
            "position_name": assignment.position.name if assignment else "",
            "remark": self.remark,
        }


class Position(db.Model):
    """公益岗位。"""

    __tablename__ = "position"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    code = db.Column(db.String(30), unique=True, nullable=False)
    category = db.Column(db.String(30), nullable=False, default="保洁")
    village_id = db.Column(db.Integer, db.ForeignKey("village.id"), nullable=False)
    daily_rate = db.Column(db.Float, nullable=False, default=0.0)
    monthly_cap = db.Column(db.Float, nullable=False, default=0.0)
    work_weekdays = db.Column(db.String(30), default="1,2,3,4,5")
    start_time = db.Column(db.String(10), default="08:00")
    end_time = db.Column(db.String(10), default="17:00")
    min_minutes = db.Column(db.Integer, default=240)
    quota = db.Column(db.Integer, default=5)
    status = db.Column(db.String(20), default="active")
    description = db.Column(db.String(200), default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    village = db.relationship("Village", back_populates="positions")
    assignments = db.relationship("Assignment", back_populates="position")

    @property
    def weekday_list(self):
        return [int(x) for x in (self.work_weekdays or "").split(",") if x.strip()]

    @property
    def occupied(self):
        return len([a for a in self.assignments if a.status == "active"])

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "category": self.category,
            "village_id": self.village_id,
            "village_name": self.village.name if self.village else "",
            "daily_rate": self.daily_rate,
            "monthly_cap": self.monthly_cap,
            "work_weekdays": self.work_weekdays,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "min_minutes": self.min_minutes,
            "quota": self.quota,
            "occupied": self.occupied,
            "status": self.status,
            "status_label": "在岗" if self.status == "active" else "停用",
            "description": self.description,
        }


class Assignment(db.Model):
    """人员岗位分配。"""

    __tablename__ = "assignment"

    id = db.Column(db.Integer, primary_key=True)
    worker_id = db.Column(db.Integer, db.ForeignKey("worker.id"), nullable=False)
    position_id = db.Column(db.Integer, db.ForeignKey("position.id"), nullable=False)
    start_date = db.Column(db.Date, nullable=False, default=date.today)
    end_date = db.Column(db.Date)
    status = db.Column(db.String(20), default="active")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    worker = db.relationship("Worker", back_populates="assignments")
    position = db.relationship("Position", back_populates="assignments")

    def to_dict(self):
        return {
            "id": self.id,
            "worker_id": self.worker_id,
            "worker_name": self.worker.user.real_name if self.worker and self.worker.user else "",
            "position_id": self.position_id,
            "position_name": self.position.name if self.position else "",
            "village_name": self.position.village.name if self.position and self.position.village else "",
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "status": self.status,
            "status_label": "在岗" if self.status == "active" else "已解聘",
        }


class Attendance(db.Model):
    """考勤记录。"""

    __tablename__ = "attendance"
    __table_args__ = (
        db.UniqueConstraint("worker_id", "work_date", name="uq_worker_date"),
    )

    id = db.Column(db.Integer, primary_key=True)
    worker_id = db.Column(db.Integer, db.ForeignKey("worker.id"), nullable=False)
    position_id = db.Column(db.Integer, db.ForeignKey("position.id"), nullable=False)
    work_date = db.Column(db.Date, nullable=False, index=True)
    check_in_at = db.Column(db.DateTime)
    check_out_at = db.Column(db.DateTime)
    check_in_lat = db.Column(db.Float)
    check_in_lng = db.Column(db.Float)
    check_in_photo = db.Column(db.String(200), default="")
    check_out_photo = db.Column(db.String(200), default="")
    work_minutes = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default=AttendanceStatus.ABSENT)
    review_status = db.Column(db.String(20), default=ReviewStatus.PENDING)
    review_by = db.Column(db.Integer, db.ForeignKey("user.id"))
    review_note = db.Column(db.String(200), default="")
    remark = db.Column(db.String(200), default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    worker = db.relationship("Worker", back_populates="attendances")
    position = db.relationship("Position")

    @property
    def status_label(self):
        return AttendanceStatus.LABELS.get(self.status, self.status)

    @property
    def review_label(self):
        return ReviewStatus.LABELS.get(self.review_status, self.review_status)

    def to_dict(self):
        return {
            "id": self.id,
            "worker_id": self.worker_id,
            "worker_name": self.worker.user.real_name if self.worker and self.worker.user else "",
            "position_id": self.position_id,
            "position_name": self.position.name if self.position else "",
            "village_name": self.position.village.name if self.position and self.position.village else "",
            "work_date": self.work_date.isoformat(),
            "check_in_at": self.check_in_at.strftime("%Y-%m-%d %H:%M:%S") if self.check_in_at else None,
            "check_out_at": self.check_out_at.strftime("%Y-%m-%d %H:%M:%S") if self.check_out_at else None,
            "work_minutes": self.work_minutes,
            "status": self.status,
            "status_label": AttendanceStatus.LABELS.get(self.status, self.status),
            "review_status": self.review_status,
            "review_label": ReviewStatus.LABELS.get(self.review_status, self.review_status),
            "review_note": self.review_note,
            "remark": self.remark,
        }


class LeaveRequest(db.Model):
    """请假申请。"""

    __tablename__ = "leave_request"

    id = db.Column(db.Integer, primary_key=True)
    worker_id = db.Column(db.Integer, db.ForeignKey("worker.id"), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    days = db.Column(db.Integer, nullable=False, default=1)
    reason = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), default="pending")
    reviewer_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    review_note = db.Column(db.String(200), default="")
    reviewed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    worker = db.relationship("Worker", back_populates="leaves")

    def to_dict(self):
        return {
            "id": self.id,
            "worker_id": self.worker_id,
            "worker_name": self.worker.user.real_name if self.worker and self.worker.user else "",
            "village_name": self.worker.village.name if self.worker and self.worker.village else "",
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "days": self.days,
            "reason": self.reason,
            "status": self.status,
            "status_label": {"pending": "待审批", "approved": "已批准", "rejected": "已驳回"}.get(self.status, self.status),
            "review_note": self.review_note,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M"),
        }


class Subsidy(db.Model):
    """月度补贴。"""

    __tablename__ = "subsidy"
    __table_args__ = (
        db.UniqueConstraint("worker_id", "month", name="uq_worker_month"),
    )

    id = db.Column(db.Integer, primary_key=True)
    worker_id = db.Column(db.Integer, db.ForeignKey("worker.id"), nullable=False)
    position_id = db.Column(db.Integer, db.ForeignKey("position.id"), nullable=False)
    month = db.Column(db.String(7), nullable=False, index=True)
    attend_days = db.Column(db.Integer, default=0)
    total_minutes = db.Column(db.Integer, default=0)
    daily_rate = db.Column(db.Float, default=0.0)
    amount = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default=SubsidyStatus.DRAFT)
    approver_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    approved_at = db.Column(db.DateTime)
    note = db.Column(db.String(200), default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    worker = db.relationship("Worker", back_populates="subsidies")
    position = db.relationship("Position")
    approver = db.relationship("User")
    logs = db.relationship("SubsidyLog", back_populates="subsidy",
                           cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "worker_id": self.worker_id,
            "worker_name": self.worker.user.real_name if self.worker and self.worker.user else "",
            "village_name": self.worker.village.name if self.worker and self.worker.village else "",
            "position_id": self.position_id,
            "position_name": self.position.name if self.position else "",
            "month": self.month,
            "attend_days": self.attend_days,
            "total_minutes": self.total_minutes,
            "daily_rate": self.daily_rate,
            "amount": round(self.amount or 0, 2),
            "status": self.status,
            "status_label": SubsidyStatus.LABELS.get(self.status, self.status),
            "approver_name": self.approver.real_name if self.approver else "",
            "approved_at": self.approved_at.strftime("%Y-%m-%d %H:%M") if self.approved_at else None,
            "note": self.note,
        }


class SubsidyLog(db.Model):
    """补贴审批流水。"""

    __tablename__ = "subsidy_log"

    id = db.Column(db.Integer, primary_key=True)
    subsidy_id = db.Column(db.Integer, db.ForeignKey("subsidy.id"), nullable=False)
    action = db.Column(db.String(30), nullable=False)
    operator_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    note = db.Column(db.String(200), default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    subsidy = db.relationship("Subsidy", back_populates="logs")
    operator = db.relationship("User")

    def to_dict(self):
        return {
            "id": self.id,
            "action": self.action,
            "operator_name": self.operator.real_name if self.operator else "系统",
            "note": self.note,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M"),
        }


class Notice(db.Model):
    """通知公告。"""

    __tablename__ = "notice"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    content = db.Column(db.Text, nullable=False)
    level = db.Column(db.String(20), default="普通")
    author_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    author = db.relationship("User")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "level": self.level,
            "author_name": self.author.real_name if self.author else "",
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M"),
        }
