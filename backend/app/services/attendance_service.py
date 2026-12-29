"""考勤判定业务逻辑。"""

from datetime import date, datetime, time, timedelta

from flask import current_app

from ..models import AttendanceStatus, Position


def _parse_hhmm(value: str):
    hour, minute = (int(x) for x in value.split(":"))
    return time(hour, minute)


def judge_status(check_in: datetime, check_out: datetime | None,
                 position: Position) -> str:
    """根据签到签退时间判断考勤状态。

    规则：超过上班时间 grace 分钟记为迟到；早于下班时间 grace 分钟签退记为早退；
    两者同时出现时以迟到优先，便于统计口径统一。
    """
    grace_late = current_app.config["LATE_GRACE_MINUTES"]
    grace_early = current_app.config["EARLY_GRACE_MINUTES"]

    start = datetime.combine(check_in.date(), _parse_hhmm(position.start_time))
    if check_in > start + timedelta(minutes=grace_late):
        return AttendanceStatus.LATE

    if check_out is not None:
        end = datetime.combine(check_out.date(), _parse_hhmm(position.end_time))
        if check_out < end - timedelta(minutes=grace_early):
            return AttendanceStatus.EARLY

    return AttendanceStatus.NORMAL


def calc_minutes(check_in: datetime, check_out: datetime) -> int:
    """计算工作时长，按分钟取整，负值归零。"""
    seconds = (check_out - check_in).total_seconds()
    return max(int(seconds // 60), 0)


def month_days(month: str):
    """返回该月的每一天。"""
    from calendar import monthrange

    year, mon = (int(x) for x in month.split("-"))
    total = monthrange(year, mon)[1]
    return [date(year, mon, day) for day in range(1, total + 1)]


def should_work(position: Position, day: date) -> bool:
    """判断某天是否为该岗位的工作日。"""
    weekdays = position.weekday_list
    return (day.isoweekday() in weekdays) if weekdays else False
