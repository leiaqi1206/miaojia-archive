import calendar
from datetime import date, timedelta


def add_interval(start: date, unit: str, count: int, anchor_day: int) -> date:
    """按周加天数；按月、按年保留锚点日，目标月份没有这一天时用当月最后一天。"""
    if count < 1:
        raise ValueError("interval")
    if unit == "week":
        return start + timedelta(days=7 * count)
    if unit == "month":
        return _shift_months(start, count, anchor_day)
    if unit == "year":
        return _shift_months(start, count * 12, anchor_day)
    raise ValueError("unit")


def _shift_months(start: date, months: int, anchor_day: int) -> date:
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(max(anchor_day, 1), last_day))


def reminder_status(today: date, next_on: date, lead_days: int) -> str:
    """提前天数之前不提醒；从提前提醒日到下一次日期是即将到期；过了下一次日期是已逾期。"""
    start = next_on - timedelta(days=lead_days)
    if today < start:
        return "not_due"
    if today <= next_on:
        return "upcoming"
    return "overdue"


def roll_next(completed_on: date, scheduled_next: date, unit: str, count: int, anchor_day: int) -> tuple[date, int]:
    """当天完成时保留原锚点。完成日不是原定日期时，改从实际完成日重新起算。"""
    anchor = anchor_day if completed_on == scheduled_next else completed_on.day
    return add_interval(completed_on, unit, count, anchor), anchor
