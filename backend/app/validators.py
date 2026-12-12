import re
from datetime import date

WEIGHT_RE = re.compile(r"^(?:0|[1-9]\d?)(?:\.\d)?$")
NUMBER_RE = re.compile(r"\d+(?:\.\d{1,2})?")
CAT_ID_RE = re.compile(r"[A-Za-z0-9_-]{8,80}")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


class InputError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status = status


def clean_text(value: object, label: str, limit: int, required: bool = False) -> str:
    if value is None:
        text = ""
    elif isinstance(value, str):
        text = value.strip()
    else:
        raise InputError(f"{label}的格式不正确。")
    if required and not text:
        raise InputError(f"请填写{label}。")
    if len(text) > limit:
        raise InputError(f"{label}请不要超过 {limit} 个字。")
    return text


def parse_username(value: object) -> str:
    name = clean_text(value, "用户名", 20, required=True)
    if len(name) < 2:
        raise InputError("用户名需要 2 到 20 个字符。")
    if any(character.isspace() for character in name):
        raise InputError("用户名不能包含空格。")
    return name


def parse_nickname(value: object) -> str:
    return clean_text(value, "昵称", 24, required=False)


def parse_family_name(value: object) -> str:
    return clean_text(value, "家庭名称", 30, required=True)


def parse_password(value: object) -> str:
    if not isinstance(value, str) or value.strip() == "":
        raise InputError("请填写密码。")
    if len(value) < 8 or len(value) > 72:
        raise InputError("密码需要 8 到 72 个字符。")
    return value


def parse_date_text(value: object, label: str, required: bool = False) -> str | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            raise InputError(f"请填写{label}。")
        return None
    if not isinstance(value, str) or not DATE_RE.fullmatch(value.strip()):
        raise InputError(f"{label}的格式不正确。")
    text = value.strip()
    try:
        date.fromisoformat(text)
    except ValueError:
        raise InputError(f"{label}的格式不正确。") from None
    return text


def parse_weight(value: object) -> float | None:
    if value is None or value == "":
        return None
    text = str(value).strip() if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""
    if not text or not WEIGHT_RE.fullmatch(text):
        raise InputError("体重请填写 0.1 到 15 kg，最多一位小数。")
    number = float(text)
    if number < 0.1 or number > 15:
        raise InputError("体重请填写 0.1 到 15 kg，最多一位小数。")
    return number


def weight_json(value: float | None) -> int | float | None:
    if value is None:
        return None
    if float(value).is_integer():
        return int(value)
    return float(value)


def parse_positive_amount(value: object) -> float:
    if isinstance(value, bool) or value is None or value == "":
        raise InputError("请填写数量。")
    text = str(value).strip()
    if not NUMBER_RE.fullmatch(text):
        raise InputError("数量请填写大于 0 的数字，最多两位小数。")
    number = float(text)
    if number <= 0:
        raise InputError("数量需要大于 0。")
    if number > 99999.99:
        raise InputError("数量太大了，请填写 99999.99 以内的数字。")
    return number


def parse_cat_id(value: object) -> str:
    if not isinstance(value, str) or not CAT_ID_RE.fullmatch(value):
        raise InputError("找不到这份资料。", 404)
    return value


def parse_schedule(body: dict[str, object], event_on: str, previous_next: str | None, previous_anchor: int | None, next_key: str = "nextOn") -> dict[str, object]:
    next_on = parse_date_text(body.get(next_key), "下一次日期")
    if next_on is None:
        return {"next_on": None, "interval_unit": None, "interval_count": None, "anchor_day": None, "lead_days": 0}
    if next_on < event_on:
        raise InputError("下一次日期不能早于这次记录的日期。")
    unit = body.get("intervalUnit")
    lead = body.get("leadDays")
    if lead is None or lead == "":
        raise InputError("请填写提前几天提醒，填 0 表示到了那天才提醒。")
    if isinstance(lead, bool) or not isinstance(lead, int) or lead < 0 or lead > 365:
        raise InputError("提前几天提醒请填写 0 到 365 的整数。")
    if unit in (None, ""):
        # 只提醒这一次：不重复，完成后这条提醒结束。
        return {"next_on": next_on, "interval_unit": None, "interval_count": None, "anchor_day": None, "lead_days": lead}
    if unit not in {"week", "month", "year"}:
        raise InputError("请选择只提醒一次，或按周、按月、按年重复。")
    count = body.get("intervalCount")
    if isinstance(count, bool) or not isinstance(count, int) or count < 1 or count > 120:
        raise InputError("重复间隔请填写 1 到 120 的整数。")
    if previous_next == next_on and previous_anchor:
        anchor = previous_anchor
    else:
        anchor = date.fromisoformat(next_on).day
    return {
        "next_on": next_on,
        "interval_unit": unit,
        "interval_count": count,
        "anchor_day": anchor,
        "lead_days": lead,
    }


def assert_not_future(value: str, today: date, label: str) -> None:
    if date.fromisoformat(value) > today:
        raise InputError(f"{label}不能晚于今天。")
