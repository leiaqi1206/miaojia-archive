import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


class FamilyAndNicknameTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.db_file = Path(self.temp.name) / "test.sqlite"
        self.previous = os.environ.get("MIAOJIA_DB_PATH")
        os.environ["MIAOJIA_DB_PATH"] = str(self.db_file)
        self.client_ctx = TestClient(app)
        self.client = self.client_ctx.__enter__()

    def tearDown(self) -> None:
        self.client_ctx.__exit__(None, None, None)
        if self.previous is None:
            os.environ.pop("MIAOJIA_DB_PATH", None)
        else:
            os.environ["MIAOJIA_DB_PATH"] = self.previous
        self.temp.cleanup()

    def test_register_with_nickname_and_display_across_auth_endpoints(self) -> None:
        reg = self.client.post(
            "/api/auth/register",
            json={"username": "lin_owner", "nickname": "阿橘爸爸", "password": "password123"},
        )
        self.assertEqual(reg.status_code, 200)
        data = reg.json()
        self.assertEqual(data["user"]["nickname"], "阿橘爸爸")
        headers = {"Authorization": f"Bearer {data['token']}"}

        me = self.client.get("/api/auth/me", headers=headers)
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["nickname"], "阿橘爸爸")

        login = self.client.post(
            "/api/auth/login",
            json={"username": "lin_owner", "password": "password123"},
        )
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.json()["user"]["nickname"], "阿橘爸爸")

        patch = self.client.patch("/api/auth/me", headers=headers, json={"nickname": "林家铲屎官"})
        self.assertEqual(patch.status_code, 200)
        self.assertEqual(patch.json()["nickname"], "林家铲屎官")

    def test_multiple_families_crud_and_cat_assignment(self) -> None:
        reg = self.client.post(
            "/api/auth/register",
            json={"username": "multi_home", "password": "password123"},
        ).json()
        headers = {"Authorization": f"Bearer {reg['token']}"}

        # 自动拥有一个默认家庭
        fams = self.client.get("/api/families", headers=headers).json()
        self.assertEqual(len(fams), 1)
        default_id = fams[0]["id"]

        # 不能删除最后一个家庭
        del_last = self.client.delete(f"/api/families/{default_id}", headers=headers)
        self.assertEqual(del_last.status_code, 400)

        # 新建第二个家庭
        created = self.client.post("/api/families", headers=headers, json={"name": "爸妈家"})
        self.assertEqual(created.status_code, 200)
        second_id = created.json()["id"]

        # 同名家庭拒绝
        dup = self.client.post("/api/families", headers=headers, json={"name": "爸妈家"})
        self.assertEqual(dup.status_code, 409)

        # 分别在两个家庭创建猫咪
        cat1 = self.client.post("/api/cats", headers=headers, json={"name": "雪球", "familyId": default_id}).json()
        cat2 = self.client.post("/api/cats", headers=headers, json={"name": "橘子", "familyId": second_id}).json()
        self.assertEqual(cat1["familyId"], default_id)
        self.assertEqual(cat2["familyId"], second_id)
        self.assertEqual(cat2["familyName"], "爸妈家")

        # 按家庭筛选猫咪
        only_second = self.client.get(f"/api/cats?familyId={second_id}", headers=headers).json()
        self.assertEqual([c["id"] for c in only_second], [cat2["id"]])

        # 有猫咪的家庭不能直接删除
        del_non_empty = self.client.delete(f"/api/families/{second_id}", headers=headers)
        self.assertEqual(del_non_empty.status_code, 400)

        # 重命名家庭
        renamed = self.client.patch(f"/api/families/{second_id}", headers=headers, json={"name": "外婆家"})
        self.assertEqual(renamed.status_code, 200)
        self.assertEqual(renamed.json()["name"], "外婆家")

        # 迁移猫咪后可以删除空家庭
        moved = self.client.patch(
            f"/api/cats/{cat2['id']}",
            headers=headers,
            json={"name": "橘子", "familyId": default_id},
        )
        self.assertEqual(moved.status_code, 200)
        self.assertEqual(moved.json()["familyId"], default_id)

        deleted = self.client.delete(f"/api/families/{second_id}", headers=headers)
        self.assertEqual(deleted.status_code, 204)


if __name__ == "__main__":
    unittest.main()
