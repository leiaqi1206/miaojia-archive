import re
import sqlite3
import uuid
from datetime import date, datetime, timedelta, timezone

from .db import connection
from .schedule import reminder_status, roll_next
from .security import hash_password, hash_token, new_token, verify_password
from .validators import (
    CAT_ID_RE,
    InputError,
    assert_not_future,
    clean_text,
    parse_cat_id,
    parse_date_text,
    parse_family_name,
    parse_nickname,
    parse_password,
    parse_positive_amount,
    parse_schedule,
    parse_username,
    parse_weight,
    weight_json,
)

DEFAULT_FAMILY_NAME = "默认家庭"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id() -> str:
    return str(uuid.uuid4())


def _ensure_default_family(conn: sqlite3.Connection, owner_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM families WHERE owner_id = ? ORDER BY created_at ASC LIMIT 1",
        (owner_id,),
    ).fetchone()
    if row is None:
        family_id = new_id()
        ts = now_iso()
        conn.execute(
            "INSERT INTO families (id, owner_id, name, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (family_id, owner_id, DEFAULT_FAMILY_NAME, ts, ts),
        )
        row = conn.execute("SELECT * FROM families WHERE id = ?", (family_id,)).fetchone()
    # 将旧数据中尚未分配家庭的猫咪归入默认家庭
    conn.execute(
        "UPDATE cats SET family_id = ? WHERE owner_id = ? AND (family_id IS NULL OR family_id = '')",
        (row["id"], owner_id),
    )
    return row


def _resolve_family(conn: sqlite3.Connection, owner_id: str, family_id: object | None) -> sqlite3.Row:
    default_family = _ensure_default_family(conn, owner_id)
    if family_id is None or family_id == "":
        return default_family
    fid = parse_cat_id(family_id)
    row = conn.execute("SELECT * FROM families WHERE id = ? AND owner_id = ?", (fid, owner_id)).fetchone()
    if row is None:
        raise InputError("找不到所选的家庭。", 404)
    return row


def family_dict(row: sqlite3.Row, cat_count: int = 0) -> dict[str, object]:
    return {
        "id": row["id"],
        "name": row["name"],
        "catCount": cat_count,
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def list_families(owner_id: str) -> list[dict[str, object]]:
    with connection() as conn:
        _ensure_default_family(conn, owner_id)
        rows = conn.execute(
            """
            SELECT families.*, COUNT(cats.id) AS cat_count
            FROM families
            LEFT JOIN cats ON cats.family_id = families.id AND cats.owner_id = families.owner_id
            WHERE families.owner_id = ?
            GROUP BY families.id
            ORDER BY families.created_at ASC
            """,
            (owner_id,),
        ).fetchall()
    return [family_dict(row, int(row["cat_count"])) for row in rows]


def create_family(owner_id: str, body: dict[str, object]) -> dict[str, object]:
    name = parse_family_name(body.get("name"))
    timestamp = now_iso()
    family_id = new_id()
    with connection() as conn:
        _ensure_default_family(conn, owner_id)
        existing = conn.execute(
            "SELECT id FROM families WHERE owner_id = ? AND LOWER(name) = ?",
            (owner_id, name.casefold()),
        ).fetchone()
        if existing is not None:
            raise InputError("已经有同名的家庭了，请换一个名称。", 409)
        conn.execute(
            "INSERT INTO families (id, owner_id, name, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (family_id, owner_id, name, timestamp, timestamp),
        )
        row = conn.execute("SELECT * FROM families WHERE id = ?", (family_id,)).fetchone()
    return family_dict(row, 0)


def update_family(owner_id: str, family_id: str, body: dict[str, object]) -> dict[str, object]:
    parse_cat_id(family_id)
    name = parse_family_name(body.get("name"))
    with connection() as conn:
        current = conn.execute(
            "SELECT * FROM families WHERE id = ? AND owner_id = ?",
            (family_id, owner_id),
        ).fetchone()
        if current is None:
            raise InputError("找不到这个家庭。", 404)
        duplicate = conn.execute(
            "SELECT id FROM families WHERE owner_id = ? AND LOWER(name) = ? AND id != ?",
            (owner_id, name.casefold(), family_id),
        ).fetchone()
        if duplicate is not None:
            raise InputError("已经有同名的家庭了，请换一个名称。", 409)
        conn.execute(
            "UPDATE families SET name = ?, updated_at = ? WHERE id = ? AND owner_id = ?",
            (name, now_iso(), family_id, owner_id),
        )
        row = conn.execute("SELECT * FROM families WHERE id = ?", (family_id,)).fetchone()
        count_row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM cats WHERE owner_id = ? AND family_id = ?",
            (owner_id, family_id),
        ).fetchone()
    return family_dict(row, int(count_row["cnt"]))


def delete_family(owner_id: str, family_id: str) -> None:
    parse_cat_id(family_id)
    with connection() as conn:
        _ensure_default_family(conn, owner_id)
        current = conn.execute(
            "SELECT * FROM families WHERE id = ? AND owner_id = ?",
            (family_id, owner_id),
        ).fetchone()
        if current is None:
            raise InputError("找不到这个家庭。", 404)
        total = conn.execute("SELECT COUNT(*) AS cnt FROM families WHERE owner_id = ?", (owner_id,)).fetchone()["cnt"]
        if total <= 1:
            raise InputError("至少需要保留一个家庭，不能删除最后一个家庭。")
        cat_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM cats WHERE owner_id = ? AND family_id = ?",
            (owner_id, family_id),
        ).fetchone()["cnt"]
        if cat_count > 0:
            raise InputError("这个家庭里还有猫咪档案，请先编辑它们移到其他家庭或删除后再删除家庭。")
        conn.execute("DELETE FROM families WHERE id = ? AND owner_id = ?", (family_id, owner_id))


def cat_dict(row: sqlite3.Row) -> dict[str, object]:
    family_name = row["family_name"] if "family_name" in row.keys() and row["family_name"] else DEFAULT_FAMILY_NAME
    return {
        "id": row["id"],
        "familyId": row["family_id"] or "",
        "familyName": family_name,
        "name": row["name"],
        "photo": row["photo"],
        "breed": row["breed"],
        "birthday": row["birthday"],
        "gender": row["gender"],
        "weight": weight_json(row["weight"]),
        "personality": row["personality"],
        "notes": row["notes"],
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def register_user(body: dict[str, object]) -> dict[str, object]:
    username = parse_username(body.get("username"))
    nickname = parse_nickname(body.get("nickname", ""))
    password = parse_password(body.get("password"))
    digest, salt = hash_password(password)
    user_id = new_id()
    created = now_iso()
    try:
        with connection() as conn:
            conn.execute(
                "INSERT INTO users (id, username, username_key, nickname, password_hash, password_salt, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user_id, username, username.casefold(), nickname, digest, salt, created),
            )
            _ensure_default_family(conn, user_id)
    except sqlite3.IntegrityError as error:
        raise InputError("这个用户名已经注册过了。", 409) from error
    token = _open_session(user_id)
    return {"token": token, "user": {"id": user_id, "username": username, "nickname": nickname}}


def login_user(body: dict[str, object]) -> dict[str, object]:
    username = parse_username(body.get("username"))
    password = parse_password(body.get("password"))
    with connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE username_key = ?", (username.casefold(),)).fetchone()
        found = None if row is None else {
            "id": row["id"],
            "username": row["username"],
            "nickname": row["nickname"] or "",
            "password_hash": row["password_hash"],
            "password_salt": row["password_salt"],
        }
    if found is None or not verify_password(password, found["password_hash"], found["password_salt"]):
        raise InputError("用户名或密码不正确。", 401)
    token = _open_session(found["id"])
    return {"token": token, "user": {"id": found["id"], "username": found["username"], "nickname": found["nickname"]}}


def update_user_profile(user_id: str, body: dict[str, object]) -> dict[str, str]:
    nickname = parse_nickname(body.get("nickname", ""))
    with connection() as conn:
        conn.execute("UPDATE users SET nickname = ? WHERE id = ?", (nickname, user_id))
        row = conn.execute("SELECT id, username, nickname FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise InputError("找不到账号。", 404)
    return {"id": row["id"], "username": row["username"], "nickname": row["nickname"] or ""}


def logout_user(token: str) -> None:
    with connection() as conn:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (hash_token(token),))


def user_from_token(token: str) -> dict[str, str]:
    with connection() as conn:
        row = conn.execute(
            """
            SELECT users.id, users.username, users.nickname FROM sessions
            JOIN users ON users.id = sessions.user_id
            WHERE sessions.token_hash = ? AND sessions.created_at >= ?
            """,
            (hash_token(token), _session_cutoff()),
        ).fetchone()
        found = None if row is None else {
            "id": row["id"],
            "username": row["username"],
            "nickname": row["nickname"] or "",
        }
    if found is None:
        raise InputError("请先登录。", 401)
    return found


SESSION_DAYS = 30


def _session_cutoff() -> str:
    return (datetime.now(timezone.utc) - timedelta(days=SESSION_DAYS)).isoformat()


def _open_session(user_id: str) -> str:
    token = new_token()
    with connection() as conn:
        conn.execute("DELETE FROM sessions WHERE created_at < ?", (_session_cutoff(),))
        conn.execute(
            "INSERT INTO sessions (token_hash, user_id, created_at) VALUES (?, ?, ?)",
            (hash_token(token), user_id, now_iso()),
        )
    return token


def _owned_cat(conn: sqlite3.Connection, owner_id: str, cat_id: str) -> sqlite3.Row:
    _ensure_default_family(conn, owner_id)
    row = conn.execute(
        """
        SELECT cats.*, families.name AS family_name
        FROM cats
        LEFT JOIN families ON families.id = cats.family_id AND families.owner_id = cats.owner_id
        WHERE cats.id = ? AND cats.owner_id = ?
        """,
        (cat_id, owner_id),
    ).fetchone()
    if row is None:
        raise InputError("找不到这份档案。", 404)
    return row


def _cat_fields(body: dict[str, object], today: date) -> dict[str, object]:
    name = clean_text(body.get("name"), "猫咪名字", 40, required=True)
    photo = body.get("photo", "")
    if not isinstance(photo, str):
        raise InputError("照片的格式不正确。")
    if photo and not re.fullmatch(r"data:image/(?:jpeg|png|webp|gif);base64,[A-Za-z0-9+/]+={0,2}", photo):
        raise InputError("照片请使用 JPG、PNG、WebP 或 GIF。")
    if len(photo) > 1_500_000:
        raise InputError("照片太大了，请换一张小一些的。")
    breed = clean_text(body.get("breed", ""), "品种", 60)
    birthday = parse_date_text(body.get("birthday", ""), "生日") or ""
    if birthday:
        assert_not_future(birthday, today, "生日")
    gender = clean_text(body.get("gender", ""), "性别", 20)
    if gender not in {"", "公猫", "母猫", "未知"}:
        raise InputError("性别请从列表中选择。")
    return {
        "name": name,
        "photo": photo,
        "breed": breed,
        "birthday": birthday,
        "gender": gender,
        "weight": parse_weight(body.get("weight")),
        "personality": clean_text(body.get("personality", ""), "性格关键词", 100),
        "notes": clean_text(body.get("notes", ""), "想记下的话", 1000),
    }


def list_cats(owner_id: str, family_id: str | None = None) -> list[dict[str, object]]:
    with connection() as conn:
        _ensure_default_family(conn, owner_id)
        query = """
            SELECT cats.*, families.name AS family_name
            FROM cats
            LEFT JOIN families ON families.id = cats.family_id AND families.owner_id = cats.owner_id
            WHERE cats.owner_id = ?
        """
        params: list[object] = [owner_id]
        if family_id:
            parse_cat_id(family_id)
            query += " AND cats.family_id = ?"
            params.append(family_id)
        query += " ORDER BY cats.updated_at DESC"
        rows = conn.execute(query, params).fetchall()
    return [cat_dict(row) for row in rows]


def get_cat(owner_id: str, cat_id: str) -> dict[str, object]:
    parse_cat_id(cat_id)
    with connection() as conn:
        return cat_dict(_owned_cat(conn, owner_id, cat_id))


def create_cat(owner_id: str, body: dict[str, object], today: date, cat_id: str | None = None) -> dict[str, object]:
    fields = _cat_fields(body, today)
    record_id = cat_id or new_id()
    if cat_id:
        parse_cat_id(cat_id)
    timestamp = now_iso()
    with connection() as conn:
        family = _resolve_family(conn, owner_id, body.get("familyId"))
        existing = conn.execute("SELECT owner_id FROM cats WHERE id = ?", (record_id,)).fetchone()
        if existing is not None:
            if existing["owner_id"] == owner_id:
                return cat_dict(_owned_cat(conn, owner_id, record_id))
            raise InputError("这份档案已经属于别的账号，没有改动。", 409)
        conn.execute(
            """
            INSERT INTO cats (
              id, owner_id, family_id, name, photo, breed, birthday, gender, weight, personality, notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id, owner_id, family["id"], fields["name"], fields["photo"], fields["breed"], fields["birthday"],
                fields["gender"], fields["weight"], fields["personality"], fields["notes"], timestamp, timestamp,
            ),
        )
        row = _owned_cat(conn, owner_id, record_id)
    return cat_dict(row)


def claim_cat(owner_id: str, body: dict[str, object], today: date) -> dict[str, object]:
    cat_id = body.get("id")
    if not isinstance(cat_id, str) or not CAT_ID_RE.fullmatch(cat_id):
        raise InputError("这份本地档案的编号不正确，没有认领。")
    return create_cat(owner_id, body, today, cat_id)


def update_cat(owner_id: str, cat_id: str, body: dict[str, object], today: date) -> dict[str, object]:
    parse_cat_id(cat_id)
    fields = _cat_fields(body, today)
    with connection() as conn:
        current = _owned_cat(conn, owner_id, cat_id)
        target_family_id = body.get("familyId") if "familyId" in body else current["family_id"]
        family = _resolve_family(conn, owner_id, target_family_id)
        conn.execute(
            """
            UPDATE cats SET family_id = ?, name = ?, photo = ?, breed = ?, birthday = ?, gender = ?, weight = ?,
              personality = ?, notes = ?, updated_at = ? WHERE id = ? AND owner_id = ?
            """,
            (
                family["id"], fields["name"], fields["photo"], fields["breed"], fields["birthday"], fields["gender"],
                fields["weight"], fields["personality"], fields["notes"], now_iso(), cat_id, owner_id,
            ),
        )
        row = _owned_cat(conn, owner_id, cat_id)
        row_created = current["created_at"]
    result = cat_dict(row)
    result["createdAt"] = row_created
    return result


def delete_cat(owner_id: str, cat_id: str) -> None:
    parse_cat_id(cat_id)
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        for table in ("weight_records", "vaccines", "dewormings", "visits", "diets", "completions"):
            conn.execute(f"DELETE FROM {table} WHERE owner_id = ? AND cat_id = ?", (owner_id, cat_id))
        conn.execute("DELETE FROM cats WHERE id = ? AND owner_id = ?", (cat_id, owner_id))


def _schedule_dict(row: sqlite3.Row, next_key: str = "next_on") -> dict[str, object]:
    return {
        "nextOn": row[next_key],
        "intervalUnit": row["interval_unit"],
        "intervalCount": row["interval_count"],
        "anchorDay": row["anchor_day"],
        "leadDays": row["lead_days"],
    }


def _completion_map(conn: sqlite3.Connection, owner_id: str, kind: str, ids: list[str]) -> dict[str, list[dict[str, str]]]:
    if not ids:
        return {}
    marks = ",".join("?" for _ in ids)
    rows = conn.execute(
        f"""
        SELECT source_id, completed_on FROM completions
        WHERE owner_id = ? AND source_kind = ? AND source_id IN ({marks})
        ORDER BY completed_on
        """,
        (owner_id, kind, *ids),
    ).fetchall()
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        grouped.setdefault(row["source_id"], []).append({"completedOn": row["completed_on"]})
    return grouped


def list_weights(owner_id: str, cat_id: str) -> list[dict[str, object]]:
    parse_cat_id(cat_id)
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        rows = conn.execute(
            "SELECT * FROM weight_records WHERE owner_id = ? AND cat_id = ? ORDER BY recorded_on DESC, created_at DESC",
            (owner_id, cat_id),
        ).fetchall()
    return [_weight_dict(row) for row in rows]


def _weight_dict(row: sqlite3.Row) -> dict[str, object]:
    return {
        "id": row["id"],
        "catId": row["cat_id"],
        "recordedOn": row["recorded_on"],
        "valueKg": weight_json(row["value_kg"]),
        "unit": "kg",
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def _require_past_or_today(value: str, today: date, label: str) -> str:
    parsed = parse_date_text(value, label, required=True)
    assert parsed is not None
    assert_not_future(parsed, today, label)
    return parsed


def save_weight(owner_id: str, cat_id: str, body: dict[str, object], today: date, record_id: str | None = None) -> dict[str, object]:
    parse_cat_id(cat_id)
    if body.get("valueKg") is None or body.get("valueKg") == "":
        raise InputError("请填写体重。空着不会自动记成一条体重。")
    value = parse_weight(body.get("valueKg"))
    if value is None:
        raise InputError("请填写体重。空着不会自动记成一条体重。")
    recorded_on = _require_past_or_today(str(body.get("recordedOn") or ""), today, "称重日期")
    timestamp = now_iso()
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        if record_id:
            parse_cat_id(record_id)
            current = conn.execute(
                "SELECT id FROM weight_records WHERE id = ? AND owner_id = ? AND cat_id = ?",
                (record_id, owner_id, cat_id),
            ).fetchone()
            if current is None:
                raise InputError("找不到这条记录。", 404)
            conn.execute(
                "UPDATE weight_records SET recorded_on = ?, value_kg = ?, updated_at = ? WHERE id = ? AND owner_id = ?",
                (recorded_on, value, timestamp, record_id, owner_id),
            )
        else:
            record_id = new_id()
            conn.execute(
                """
                INSERT INTO weight_records (id, owner_id, cat_id, recorded_on, value_kg, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (record_id, owner_id, cat_id, recorded_on, value, timestamp, timestamp),
            )
        row = conn.execute("SELECT * FROM weight_records WHERE id = ? AND owner_id = ?", (record_id, owner_id)).fetchone()
    return _weight_dict(row)


def delete_weight(owner_id: str, cat_id: str, record_id: str) -> None:
    _delete_owned("weight_records", owner_id, cat_id, record_id)


def list_vaccines(owner_id: str, cat_id: str) -> list[dict[str, object]]:
    return _list_item_records("vaccines", "vaccine", owner_id, cat_id, "given_on")


def save_vaccine(owner_id: str, cat_id: str, body: dict[str, object], today: date, record_id: str | None = None) -> dict[str, object]:
    item = clean_text(body.get("item"), "接种项目", 80, required=True)
    given_on = _require_past_or_today(str(body.get("givenOn") or ""), today, "接种日期")
    return _save_item_record("vaccines", "vaccine", owner_id, cat_id, body, record_id, item, given_on, "given_on")


def delete_vaccine(owner_id: str, cat_id: str, record_id: str) -> None:
    _delete_with_reminder("vaccines", "vaccine", owner_id, cat_id, record_id)


def list_dewormings(owner_id: str, cat_id: str) -> list[dict[str, object]]:
    return _list_item_records("dewormings", "deworm", owner_id, cat_id, "given_on")


def save_deworming(owner_id: str, cat_id: str, body: dict[str, object], today: date, record_id: str | None = None) -> dict[str, object]:
    item = clean_text(body.get("item"), "项目或用药", 80, required=True)
    given_on = _require_past_or_today(str(body.get("givenOn") or ""), today, "驱虫日期")
    return _save_item_record("dewormings", "deworm", owner_id, cat_id, body, record_id, item, given_on, "given_on")


def delete_deworming(owner_id: str, cat_id: str, record_id: str) -> None:
    _delete_with_reminder("dewormings", "deworm", owner_id, cat_id, record_id)


def _item_dict(row: sqlite3.Row, completions: list[dict[str, str]]) -> dict[str, object]:
    return {
        "id": row["id"],
        "catId": row["cat_id"],
        "item": row["item"],
        "givenOn": row["given_on"],
        "notes": row["notes"],
        "completions": completions,
        **_schedule_dict(row),
    }


def _list_item_records(table: str, kind: str, owner_id: str, cat_id: str, date_column: str) -> list[dict[str, object]]:
    parse_cat_id(cat_id)
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        rows = conn.execute(
            f"SELECT * FROM {table} WHERE owner_id = ? AND cat_id = ? ORDER BY {date_column} DESC, created_at DESC",
            (owner_id, cat_id),
        ).fetchall()
        history = _completion_map(conn, owner_id, kind, [row["id"] for row in rows])
    return [_item_dict(row, history.get(row["id"], [])) for row in rows]


def _save_item_record(table: str, kind: str, owner_id: str, cat_id: str, body: dict[str, object], record_id: str | None, item: str, given_on: str, date_column: str) -> dict[str, object]:
    parse_cat_id(cat_id)
    notes = clean_text(body.get("notes", ""), "备注", 1000)
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        previous_next = None
        previous_anchor = None
        if record_id:
            parse_cat_id(record_id)
            current = conn.execute(
                f"SELECT * FROM {table} WHERE id = ? AND owner_id = ? AND cat_id = ?",
                (record_id, owner_id, cat_id),
            ).fetchone()
            if current is None:
                raise InputError("找不到这条记录。", 404)
            previous_next = current["next_on"]
            previous_anchor = current["anchor_day"]
        schedule = parse_schedule(body, given_on, previous_next, previous_anchor)
        timestamp = now_iso()
        values = (
            item, given_on, schedule["next_on"], schedule["interval_unit"], schedule["interval_count"],
            schedule["anchor_day"], schedule["lead_days"], notes, timestamp,
        )
        if record_id:
            conn.execute(
                f"""
                UPDATE {table} SET item = ?, {date_column} = ?, next_on = ?, interval_unit = ?, interval_count = ?,
                  anchor_day = ?, lead_days = ?, notes = ?, updated_at = ?
                WHERE id = ? AND owner_id = ? AND cat_id = ?
                """,
                (*values, record_id, owner_id, cat_id),
            )
        else:
            record_id = new_id()
            conn.execute(
                f"""
                INSERT INTO {table} (
                  id, owner_id, cat_id, item, {date_column}, next_on, interval_unit, interval_count,
                  anchor_day, lead_days, notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (record_id, owner_id, cat_id, *values, timestamp),
            )
        row = conn.execute(f"SELECT * FROM {table} WHERE id = ? AND owner_id = ?", (record_id, owner_id)).fetchone()
        history = _completion_map(conn, owner_id, kind, [record_id])
    return _item_dict(row, history.get(record_id, []))


def list_visits(owner_id: str, cat_id: str) -> list[dict[str, object]]:
    parse_cat_id(cat_id)
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        rows = conn.execute(
            "SELECT * FROM visits WHERE owner_id = ? AND cat_id = ? ORDER BY visited_on DESC, created_at DESC",
            (owner_id, cat_id),
        ).fetchall()
        history = _completion_map(conn, owner_id, "visit", [row["id"] for row in rows])
    return [_visit_dict(row, history.get(row["id"], [])) for row in rows]


def _visit_dict(row: sqlite3.Row, completions: list[dict[str, str]]) -> dict[str, object]:
    schedule = _schedule_dict(row, "follow_up_on")
    schedule["followUpOn"] = schedule.pop("nextOn")
    return {
        "id": row["id"],
        "catId": row["cat_id"],
        "visitedOn": row["visited_on"],
        "symptoms": row["symptoms"],
        "diagnosis": row["diagnosis"],
        "medication": row["medication"],
        "completions": completions,
        **schedule,
    }


def save_visit(owner_id: str, cat_id: str, body: dict[str, object], today: date, record_id: str | None = None) -> dict[str, object]:
    parse_cat_id(cat_id)
    visited_on = _require_past_or_today(str(body.get("visitedOn") or ""), today, "就诊日期")
    symptoms = clean_text(body.get("symptoms", ""), "症状", 1000)
    diagnosis = clean_text(body.get("diagnosis", ""), "诊断", 1000)
    medication = clean_text(body.get("medication", ""), "用药备注", 1000)
    if not symptoms and not diagnosis and not medication:
        raise InputError("请至少填写症状、诊断或用药备注中的一项。")
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        previous_next = None
        previous_anchor = None
        if record_id:
            parse_cat_id(record_id)
            current = conn.execute(
                "SELECT * FROM visits WHERE id = ? AND owner_id = ? AND cat_id = ?",
                (record_id, owner_id, cat_id),
            ).fetchone()
            if current is None:
                raise InputError("找不到这条记录。", 404)
            previous_next = current["follow_up_on"]
            previous_anchor = current["anchor_day"]
        aliased = dict(body)
        if "followUpOn" in body and "nextOn" not in body:
            aliased["nextOn"] = body.get("followUpOn")
        schedule = parse_schedule(aliased, visited_on, previous_next, previous_anchor)
        timestamp = now_iso()
        values = (
            visited_on, symptoms, diagnosis, medication, schedule["next_on"], schedule["interval_unit"],
            schedule["interval_count"], schedule["anchor_day"], schedule["lead_days"], timestamp,
        )
        if record_id:
            conn.execute(
                """
                UPDATE visits SET visited_on = ?, symptoms = ?, diagnosis = ?, medication = ?, follow_up_on = ?,
                  interval_unit = ?, interval_count = ?, anchor_day = ?, lead_days = ?, updated_at = ?
                WHERE id = ? AND owner_id = ? AND cat_id = ?
                """,
                (*values, record_id, owner_id, cat_id),
            )
        else:
            record_id = new_id()
            conn.execute(
                """
                INSERT INTO visits (
                  id, owner_id, cat_id, visited_on, symptoms, diagnosis, medication, follow_up_on,
                  interval_unit, interval_count, anchor_day, lead_days, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (record_id, owner_id, cat_id, *values, timestamp),
            )
        row = conn.execute("SELECT * FROM visits WHERE id = ? AND owner_id = ?", (record_id, owner_id)).fetchone()
        history = _completion_map(conn, owner_id, "visit", [record_id])
    return _visit_dict(row, history.get(record_id, []))


def delete_visit(owner_id: str, cat_id: str, record_id: str) -> None:
    _delete_with_reminder("visits", "visit", owner_id, cat_id, record_id)


def list_diets(owner_id: str, cat_id: str) -> list[dict[str, object]]:
    parse_cat_id(cat_id)
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        rows = conn.execute(
            "SELECT * FROM diets WHERE owner_id = ? AND cat_id = ? ORDER BY recorded_on DESC, created_at DESC",
            (owner_id, cat_id),
        ).fetchall()
    return [_diet_dict(row) for row in rows]


def _diet_dict(row: sqlite3.Row) -> dict[str, object]:
    amount = row["amount"]
    amount_json: int | float = int(amount) if float(amount).is_integer() else float(amount)
    return {
        "id": row["id"],
        "catId": row["cat_id"],
        "recordedOn": row["recorded_on"],
        "food": row["food"],
        "amount": amount_json,
        "unit": row["unit"],
        "notes": row["notes"],
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def save_diet(owner_id: str, cat_id: str, body: dict[str, object], today: date, record_id: str | None = None) -> dict[str, object]:
    parse_cat_id(cat_id)
    recorded_on = _require_past_or_today(str(body.get("recordedOn") or ""), today, "日期")
    food = clean_text(body.get("food"), "食物", 80, required=True)
    amount = parse_positive_amount(body.get("amount"))
    unit = body.get("unit")
    if unit not in {"g", "ml", "份"}:
        raise InputError("请选择单位：g、ml 或份。")
    notes = clean_text(body.get("notes", ""), "备注", 1000)
    timestamp = now_iso()
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        if record_id:
            parse_cat_id(record_id)
            current = conn.execute(
                "SELECT id FROM diets WHERE id = ? AND owner_id = ? AND cat_id = ?",
                (record_id, owner_id, cat_id),
            ).fetchone()
            if current is None:
                raise InputError("找不到这条记录。", 404)
            conn.execute(
                """
                UPDATE diets SET recorded_on = ?, food = ?, amount = ?, unit = ?, notes = ?, updated_at = ?
                WHERE id = ? AND owner_id = ? AND cat_id = ?
                """,
                (recorded_on, food, amount, unit, notes, timestamp, record_id, owner_id, cat_id),
            )
        else:
            record_id = new_id()
            conn.execute(
                """
                INSERT INTO diets (id, owner_id, cat_id, recorded_on, food, amount, unit, notes, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (record_id, owner_id, cat_id, recorded_on, food, amount, unit, notes, timestamp, timestamp),
            )
        row = conn.execute("SELECT * FROM diets WHERE id = ? AND owner_id = ?", (record_id, owner_id)).fetchone()
    return _diet_dict(row)


def delete_diet(owner_id: str, cat_id: str, record_id: str) -> None:
    _delete_owned("diets", owner_id, cat_id, record_id)


def _delete_owned(table: str, owner_id: str, cat_id: str, record_id: str) -> None:
    parse_cat_id(cat_id)
    parse_cat_id(record_id)
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        current = conn.execute(
            f"SELECT id FROM {table} WHERE id = ? AND owner_id = ? AND cat_id = ?",
            (record_id, owner_id, cat_id),
        ).fetchone()
        if current is None:
            raise InputError("找不到这条记录。", 404)
        conn.execute(f"DELETE FROM {table} WHERE id = ? AND owner_id = ? AND cat_id = ?", (record_id, owner_id, cat_id))


def _delete_with_reminder(table: str, kind: str, owner_id: str, cat_id: str, record_id: str) -> None:
    parse_cat_id(cat_id)
    parse_cat_id(record_id)
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        current = conn.execute(
            f"SELECT id FROM {table} WHERE id = ? AND owner_id = ? AND cat_id = ?",
            (record_id, owner_id, cat_id),
        ).fetchone()
        if current is None:
            raise InputError("找不到这条记录。", 404)
        conn.execute(
            "DELETE FROM completions WHERE owner_id = ? AND source_kind = ? AND source_id = ?",
            (owner_id, kind, record_id),
        )
        conn.execute(f"DELETE FROM {table} WHERE id = ? AND owner_id = ? AND cat_id = ?", (record_id, owner_id, cat_id))


def complete_item(table: str, kind: str, owner_id: str, cat_id: str, record_id: str, body: dict[str, object], today: date, next_column: str = "next_on") -> dict[str, object]:
    parse_cat_id(cat_id)
    parse_cat_id(record_id)
    completed_on = parse_date_text(body.get("completedOn"), "完成日期", required=True)
    assert completed_on is not None
    assert_not_future(completed_on, today, "完成日期")
    with connection() as conn:
        _owned_cat(conn, owner_id, cat_id)
        row = conn.execute(
            f"SELECT * FROM {table} WHERE id = ? AND owner_id = ? AND cat_id = ?",
            (record_id, owner_id, cat_id),
        ).fetchone()
        if row is None:
            raise InputError("找不到这条记录。", 404)
        scheduled = row[next_column]
        if not scheduled:
            raise InputError("这条记录没有下一次安排，不能标记完成。")
        event_on = row["visited_on" if kind == "visit" else "given_on"]
        if completed_on < event_on:
            raise InputError("完成日期不能早于这条记录的日期。")
        # 先锁住这一条记录，避免两个请求同时通过检查后都写入。
        conn.execute(f"UPDATE {table} SET updated_at = updated_at WHERE id = ? AND owner_id = ?", (record_id, owner_id))
        latest = conn.execute(
            "SELECT MAX(completed_on) AS latest FROM completions WHERE owner_id = ? AND source_kind = ? AND source_id = ?",
            (owner_id, kind, record_id),
        ).fetchone()
        if latest["latest"] == completed_on:
            raise InputError("这一天已经标记过完成了。", 409)
        if latest["latest"] is not None and completed_on < latest["latest"]:
            raise InputError("完成日期不能早于已经记录过的完成日期。")
        if row["interval_unit"] and row["interval_count"] and row["anchor_day"]:
            next_value, anchor = roll_next(
                date.fromisoformat(completed_on),
                date.fromisoformat(scheduled),
                row["interval_unit"],
                row["interval_count"],
                row["anchor_day"],
            )
            nxt: str | None = next_value.isoformat()
        else:
            # 只提醒一次：完成后这条提醒结束，历史保留。
            nxt, anchor = None, None
        conn.execute(
            """
            INSERT INTO completions (id, owner_id, cat_id, source_kind, source_id, completed_on, previous_next_on, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (new_id(), owner_id, cat_id, kind, record_id, completed_on, scheduled, now_iso()),
        )
        conn.execute(
            f"UPDATE {table} SET {next_column} = ?, anchor_day = ?, updated_at = ? WHERE id = ? AND owner_id = ?",
            (nxt, anchor, now_iso(), record_id, owner_id),
        )
    if kind == "visit":
        return _read_visit(owner_id, record_id)
    return _read_item(table, kind, owner_id, record_id)


def _read_item(table: str, kind: str, owner_id: str, record_id: str) -> dict[str, object]:
    with connection() as conn:
        row = conn.execute(f"SELECT * FROM {table} WHERE id = ? AND owner_id = ?", (record_id, owner_id)).fetchone()
        history = _completion_map(conn, owner_id, kind, [record_id])
    return _item_dict(row, history.get(record_id, []))


def _read_visit(owner_id: str, record_id: str) -> dict[str, object]:
    with connection() as conn:
        row = conn.execute("SELECT * FROM visits WHERE id = ? AND owner_id = ?", (record_id, owner_id)).fetchone()
        history = _completion_map(conn, owner_id, "visit", [record_id])
    return _visit_dict(row, history.get(record_id, []))


def list_reminders(owner_id: str, today: date, cat_id: str | None = None, family_id: str | None = None) -> list[dict[str, object]]:
    if cat_id:
        parse_cat_id(cat_id)
    if family_id:
        parse_cat_id(family_id)
    sources = (
        ("vaccines", "vaccine", "疫苗", "item", "next_on"),
        ("dewormings", "deworm", "驱虫", "item", "next_on"),
        ("visits", "visit", "复诊", "symptoms", "follow_up_on"),
    )
    items: list[dict[str, object]] = []
    with connection() as conn:
        _ensure_default_family(conn, owner_id)
        if cat_id:
            _owned_cat(conn, owner_id, cat_id)
        for table, kind, label, title_column, next_column in sources:
            query = f"""
                SELECT records.*, cats.name AS cat_name, cats.birthday AS cat_birthday,
                       cats.family_id AS family_id, families.name AS family_name
                FROM {table} AS records
                JOIN cats ON cats.id = records.cat_id AND cats.owner_id = records.owner_id
                LEFT JOIN families ON families.id = cats.family_id AND families.owner_id = cats.owner_id
                WHERE records.owner_id = ? AND records.{next_column} IS NOT NULL
            """
            params: list[object] = [owner_id]
            if cat_id:
                query += " AND records.cat_id = ?"
                params.append(cat_id)
            if family_id:
                query += " AND cats.family_id = ?"
                params.append(family_id)
            rows = conn.execute(query, params).fetchall()
            for row in rows:
                status = reminder_status(today, date.fromisoformat(row[next_column]), row["lead_days"] or 0)
                if status == "not_due":
                    continue
                title_value = row[title_column] or row["diagnosis"] or row["medication"] or "就诊"
                items.append({
                    "id": f"{kind}:{row['id']}",
                    "catId": row["cat_id"],
                    "catName": row["cat_name"],
                    "catBirthday": row["cat_birthday"],
                    "familyId": row["family_id"] or "",
                    "familyName": row["family_name"] or DEFAULT_FAMILY_NAME,
                    "sourceKind": kind,
                    "sourceId": row["id"],
                    "title": f"{label}：{title_value}",
                    "nextOn": row[next_column],
                    "leadDays": row["lead_days"] or 0,
                    "status": status,
                })
    items.sort(key=lambda item: (str(item["status"] != "overdue"), str(item["nextOn"]), str(item["catName"])))
    return items
