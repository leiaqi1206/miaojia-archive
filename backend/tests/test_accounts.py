import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import init_db
from app.main import app


class AccountAndRecordTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["MIAOJIA_DB_PATH"] = str(Path(self.tmp.name) / "test.sqlite")
        init_db()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.tmp.cleanup()
        os.environ.pop("MIAOJIA_DB_PATH", None)

    def register(self, username: str, password: str = "password1") -> str:
        response = self.client.post("/api/auth/register", json={"username": username, "password": password})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertNotIn(password, response.text)
        self.assertNotIn("password_hash", response.text)
        return response.json()["token"]

    def auth(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def make_cat(self, token: str, name: str = "小橘") -> str:
        response = self.client.post("/api/cats", headers=self.auth(token), json={"name": name, "weight": ""})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["id"]

    def test_register_rejects_blank_short_and_duplicate_usernames(self) -> None:
        blank = self.client.post("/api/auth/register", json={"username": "  ", "password": "password1"})
        short = self.client.post("/api/auth/register", json={"username": "甲号", "password": "short"})
        self.assertEqual(blank.status_code, 400)
        self.assertIn("用户名", blank.json()["detail"])
        self.assertEqual(short.status_code, 400)
        self.assertIn("密码", short.json()["detail"])
        self.register("验收甲")
        duplicate = self.client.post("/api/auth/register", json={"username": "验收甲", "password": "password1"})
        self.assertEqual(duplicate.status_code, 409)

    def test_login_logout_and_refresh_session(self) -> None:
        self.register("验收乙")
        wrong = self.client.post("/api/auth/login", json={"username": "验收乙", "password": "wrong-pass"})
        self.assertEqual(wrong.status_code, 401)
        good = self.client.post("/api/auth/login", json={"username": "验收乙", "password": "password1"})
        token = good.json()["token"]
        me = self.client.get("/api/auth/me", headers=self.auth(token))
        self.assertEqual(me.json()["username"], "验收乙")
        self.assertEqual(self.client.post("/api/auth/logout", headers=self.auth(token)).status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me", headers=self.auth(token)).status_code, 401)
        self.assertEqual(self.client.get("/api/cats").status_code, 401)

    def test_other_account_cannot_read_or_change_records(self) -> None:
        token_a = self.register("账号甲")
        token_b = self.register("账号乙")
        cat_id = self.make_cat(token_a, "权限猫")
        vaccine = self.client.post(
            f"/api/cats/{cat_id}/vaccines",
            headers=self.auth(token_a),
            json={"item": "猫三联", "givenOn": "2026-01-01", "nextOn": "2026-04-30", "intervalUnit": "month", "intervalCount": 3, "leadDays": 7},
        )
        self.assertEqual(vaccine.status_code, 200, vaccine.text)
        record_id = vaccine.json()["id"]
        denied = (
            self.client.get(f"/api/cats/{cat_id}", headers=self.auth(token_b)),
            self.client.patch(f"/api/cats/{cat_id}", headers=self.auth(token_b), json={"name": "被改掉"}),
            self.client.delete(f"/api/cats/{cat_id}", headers=self.auth(token_b)),
            self.client.get(f"/api/cats/{cat_id}/vaccines", headers=self.auth(token_b)),
            self.client.patch(
                f"/api/cats/{cat_id}/vaccines/{record_id}",
                headers=self.auth(token_b),
                json={"item": "不该改", "givenOn": "2026-01-01"},
            ),
        )
        for response in denied:
            self.assertEqual(response.status_code, 404, response.text)
        reminders = self.client.get("/api/reminders?today=2026-04-30", headers=self.auth(token_b))
        self.assertEqual(reminders.status_code, 200, reminders.text)
        self.assertEqual(reminders.json(), [])
        still = self.client.get(f"/api/cats/{cat_id}", headers=self.auth(token_a))
        self.assertEqual(still.json()["name"], "权限猫")

    def test_weight_history_rejects_empty_and_invalid_values(self) -> None:
        token = self.register("体重号")
        cat_id = self.make_cat(token)
        today = date.today().isoformat()
        empty = self.client.post(f"/api/cats/{cat_id}/weights", headers=self.auth(token), json={"recordedOn": today, "valueKg": ""})
        invalid = self.client.post(f"/api/cats/{cat_id}/weights", headers=self.auth(token), json={"recordedOn": today, "valueKg": 20})
        self.assertEqual(empty.status_code, 400)
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(self.client.get(f"/api/cats/{cat_id}/weights", headers=self.auth(token)).json(), [])
        saved = self.client.post(f"/api/cats/{cat_id}/weights", headers=self.auth(token), json={"recordedOn": today, "valueKg": "4.5"})
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertEqual(saved.json()["unit"], "kg")
        again = self.client.get(f"/api/cats/{cat_id}/weights", headers=self.auth(token))
        self.assertEqual(again.json()[0]["valueKg"], 4.5)

    def test_profile_weight_still_rejects_out_of_range(self) -> None:
        token = self.register("档案体重")
        rejected = self.client.post("/api/cats", headers=self.auth(token), json={"name": "范围猫", "weight": "20"})
        self.assertEqual(rejected.status_code, 400)
        saved = self.client.post("/api/cats", headers=self.auth(token), json={"name": "范围猫", "weight": ""})
        self.assertIsNone(saved.json()["weight"])

    def test_vaccine_reminder_window_complete_and_delete(self) -> None:
        token = self.register("疫苗号")
        cat_id = self.make_cat(token, "疫苗猫")
        created = self.client.post(
            f"/api/cats/{cat_id}/vaccines",
            headers=self.auth(token),
            json={"item": "猫三联", "givenOn": "2026-01-01", "nextOn": "2026-04-30", "intervalUnit": "month", "intervalCount": 1, "leadDays": 7},
        )
        record_id = created.json()["id"]
        hidden = self.client.get("/api/reminders?today=2026-04-22", headers=self.auth(token))
        upcoming = self.client.get("/api/reminders?today=2026-04-23", headers=self.auth(token))
        overdue = self.client.get("/api/reminders?today=2026-05-01", headers=self.auth(token))
        self.assertEqual(hidden.json(), [])
        self.assertEqual(upcoming.json()[0]["status"], "upcoming")
        self.assertEqual(overdue.json()[0]["status"], "overdue")
        done = self.client.post(
            f"/api/cats/{cat_id}/vaccines/{record_id}/complete",
            headers=self.auth(token),
            json={"completedOn": "2026-04-30"},
        )
        self.assertEqual(done.status_code, 200, done.text)
        self.assertEqual(done.json()["nextOn"], "2026-05-30")
        self.assertEqual(done.json()["anchorDay"], 30)
        self.assertEqual(done.json()["completions"], [{"completedOn": "2026-04-30"}])
        self.client.delete(f"/api/cats/{cat_id}/vaccines/{record_id}", headers=self.auth(token))
        self.assertEqual(self.client.get("/api/reminders?today=2026-05-30", headers=self.auth(token)).json(), [])

    def test_month_end_completion_keeps_anchor_until_a_different_day(self) -> None:
        token = self.register("月底号")
        cat_id = self.make_cat(token)
        created = self.client.post(
            f"/api/cats/{cat_id}/dewormings",
            headers=self.auth(token),
            json={"item": "体内驱虫", "givenOn": "2026-01-01", "nextOn": "2026-01-31", "intervalUnit": "month", "intervalCount": 1, "leadDays": 0},
        )
        record_id = created.json()["id"]
        first = self.client.post(
            f"/api/cats/{cat_id}/dewormings/{record_id}/complete",
            headers=self.auth(token),
            json={"completedOn": "2026-01-31"},
        )
        self.assertEqual(first.json()["nextOn"], "2026-02-28")
        self.assertEqual(first.json()["anchorDay"], 31)
        second = self.client.post(
            f"/api/cats/{cat_id}/dewormings/{record_id}/complete",
            headers=self.auth(token),
            json={"completedOn": "2026-02-28"},
        )
        self.assertEqual(second.json()["nextOn"], "2026-03-31")
        self.assertEqual(len(second.json()["completions"]), 2)

    def test_visit_without_follow_up_does_not_remind_and_diet_has_a_unit(self) -> None:
        token = self.register("就诊饮食")
        cat_id = self.make_cat(token, "看病猫")
        missing = self.client.post(f"/api/cats/{cat_id}/visits", headers=self.auth(token), json={"visitedOn": "2026-04-01"})
        self.assertEqual(missing.status_code, 400)
        visit = self.client.post(
            f"/api/cats/{cat_id}/visits",
            headers=self.auth(token),
            json={"visitedOn": "2026-04-01", "symptoms": "呕吐", "followUpOn": "2026-04-10", "intervalUnit": "week", "intervalCount": 1, "leadDays": 2},
        )
        self.assertEqual(visit.status_code, 200, visit.text)
        shown = self.client.get("/api/reminders?today=2026-04-08", headers=self.auth(token))
        self.assertEqual(shown.json()[0]["sourceKind"], "visit")
        early = self.client.get("/api/reminders?today=2026-04-07", headers=self.auth(token))
        self.assertEqual(early.json(), [])
        bad_diet = self.client.post(
            f"/api/cats/{cat_id}/diets",
            headers=self.auth(token),
            json={"recordedOn": date.today().isoformat(), "food": "罐头", "amount": "", "unit": "g"},
        )
        self.assertEqual(bad_diet.status_code, 400)
        diet = self.client.post(
            f"/api/cats/{cat_id}/diets",
            headers=self.auth(token),
            json={"recordedOn": date.today().isoformat(), "food": "罐头", "amount": "40", "unit": "g", "notes": "晚上"},
        )
        self.assertEqual(diet.json()["unit"], "g")
        future = (date.today() + timedelta(days=1)).isoformat()
        rejected = self.client.post(
            f"/api/cats/{cat_id}/diets",
            headers=self.auth(token),
            json={"recordedOn": future, "food": "罐头", "amount": "1", "unit": "份"},
        )
        self.assertEqual(rejected.status_code, 400)

    def test_editing_interval_does_not_rewrite_completion_history(self) -> None:
        token = self.register("修改周期")
        cat_id = self.make_cat(token)
        created = self.client.post(
            f"/api/cats/{cat_id}/vaccines",
            headers=self.auth(token),
            json={"item": "狂犬", "givenOn": "2026-01-01", "nextOn": "2026-02-01", "intervalUnit": "month", "intervalCount": 1, "leadDays": 3},
        )
        record_id = created.json()["id"]
        self.client.post(
            f"/api/cats/{cat_id}/vaccines/{record_id}/complete",
            headers=self.auth(token),
            json={"completedOn": "2026-02-01"},
        )
        edited = self.client.patch(
            f"/api/cats/{cat_id}/vaccines/{record_id}",
            headers=self.auth(token),
            json={"item": "狂犬", "givenOn": "2026-01-01", "nextOn": "2026-03-01", "intervalUnit": "year", "intervalCount": 1, "leadDays": 10},
        )
        self.assertEqual(edited.json()["intervalUnit"], "year")
        self.assertEqual(edited.json()["leadDays"], 10)
        self.assertEqual(edited.json()["completions"], [{"completedOn": "2026-02-01"}])

    def test_claim_keeps_the_original_id(self) -> None:
        token = self.register("认领号")
        original = "13aa2b0b-9d91-47b7-a8e4-d5adbfccc363"
        claimed = self.client.post(
            "/api/cats/claim",
            headers=self.auth(token),
            json={"id": original, "name": "原来的猫", "photo": "", "weight": None},
        )
        self.assertEqual(claimed.status_code, 200, claimed.text)
        self.assertEqual(claimed.json()["id"], original)

    def test_completion_rules_after_independent_review(self) -> None:
        token = self.register("复查号")
        cat_id = self.make_cat(token)
        headers = self.auth(token)
        base = f"/api/cats/{cat_id}/dewormings"
        created = self.client.post(
            base, headers=headers,
            json={"item": "体内驱虫", "givenOn": "2026-01-01", "nextOn": "2026-02-01", "intervalUnit": "month", "intervalCount": 1, "leadDays": 3},
        ).json()
        url = f"{base}/{created['id']}/complete"
        # 不能早于记录日期，也不能留空
        self.assertEqual(self.client.post(url, headers=headers, json={"completedOn": "2025-01-01"}).status_code, 400)
        self.assertEqual(self.client.post(url, headers=headers, json={"completedOn": ""}).status_code, 400)
        first = self.client.post(url, headers=headers, json={"completedOn": "2026-02-01"})
        self.assertEqual(first.status_code, 200, first.text)
        # 同一天不能重复标记，历史只留一条
        again = self.client.post(url, headers=headers, json={"completedOn": "2026-02-01"})
        self.assertEqual(again.status_code, 409)
        listed = self.client.get(base, headers=headers).json()[0]
        self.assertEqual(listed["completions"], [{"completedOn": "2026-02-01"}])
        self.assertEqual(listed["nextOn"], "2026-03-01")

    def test_record_dates_cannot_be_in_the_future(self) -> None:
        token = self.register("日期号")
        cat_id = self.make_cat(token)
        headers = self.auth(token)
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        vaccine = self.client.post(f"/api/cats/{cat_id}/vaccines", headers=headers, json={"item": "猫三联", "givenOn": tomorrow})
        deworm = self.client.post(f"/api/cats/{cat_id}/dewormings", headers=headers, json={"item": "体内驱虫", "givenOn": tomorrow})
        visit = self.client.post(f"/api/cats/{cat_id}/visits", headers=headers, json={"visitedOn": tomorrow, "symptoms": "咳嗽"})
        for response in (vaccine, deworm, visit):
            self.assertEqual(response.status_code, 400, response.text)
            self.assertIn("不能晚于今天", response.json()["detail"])

    def test_one_time_reminder_ends_after_completion(self) -> None:
        token = self.register("一次号")
        cat_id = self.make_cat(token)
        headers = self.auth(token)
        visit = self.client.post(
            f"/api/cats/{cat_id}/visits", headers=headers,
            json={"visitedOn": "2026-03-01", "symptoms": "咳嗽", "followUpOn": "2026-03-10", "intervalUnit": "", "leadDays": 2},
        )
        self.assertEqual(visit.status_code, 200, visit.text)
        self.assertIsNone(visit.json()["intervalUnit"])
        shown = self.client.get("/api/reminders", headers=headers, params={"today": "2026-03-09"}).json()
        self.assertEqual([item["status"] for item in shown], ["upcoming"])
        done = self.client.post(
            f"/api/cats/{cat_id}/visits/{visit.json()['id']}/complete", headers=headers, json={"completedOn": "2026-03-10"},
        )
        self.assertEqual(done.status_code, 200, done.text)
        self.assertIsNone(done.json()["followUpOn"])
        self.assertEqual(done.json()["completions"], [{"completedOn": "2026-03-10"}])
        self.assertEqual(self.client.get("/api/reminders", headers=headers, params={"today": "2026-03-11"}).json(), [])

    def test_schedule_requires_an_explicit_lead_time_and_amount_messages(self) -> None:
        token = self.register("提前号")
        cat_id = self.make_cat(token)
        headers = self.auth(token)
        blank_lead = self.client.post(
            f"/api/cats/{cat_id}/vaccines", headers=headers,
            json={"item": "猫三联", "givenOn": "2026-01-01", "nextOn": "2026-04-01", "intervalUnit": "month", "intervalCount": 1, "leadDays": ""},
        )
        self.assertEqual(blank_lead.status_code, 400)
        self.assertIn("提前几天", blank_lead.json()["detail"])
        huge = self.client.post(
            f"/api/cats/{cat_id}/diets", headers=headers,
            json={"recordedOn": "2026-01-01", "food": "罐头", "amount": "99999999", "unit": "g"},
        )
        self.assertEqual(huge.status_code, 400)
        self.assertIn("太大", huge.json()["detail"])

    def test_expired_session_is_rejected(self) -> None:
        import sqlite3
        token = self.register("过期号")
        headers = self.auth(token)
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 200)
        conn = sqlite3.connect(os.environ["MIAOJIA_DB_PATH"])
        conn.execute("UPDATE sessions SET created_at = ?", ("2000-01-01T00:00:00+00:00",))
        conn.commit()
        conn.close()
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401)


if __name__ == "__main__":
    unittest.main()
