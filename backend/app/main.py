from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated

from fastapi import Body, Depends, FastAPI, Header, HTTPException
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.requests import Request

from .db import init_db
from .repository import (
    claim_cat,
    complete_item,
    create_cat,
    create_family,
    delete_cat,
    delete_deworming,
    delete_diet,
    delete_family,
    delete_vaccine,
    delete_visit,
    delete_weight,
    get_cat,
    list_cats,
    list_dewormings,
    list_diets,
    list_families,
    list_reminders,
    list_vaccines,
    list_visits,
    list_weights,
    login_user,
    logout_user,
    register_user,
    save_deworming,
    save_diet,
    save_vaccine,
    save_visit,
    save_weight,
    update_cat,
    update_family,
    update_user_profile,
    user_from_token,
)
from .validators import InputError, parse_date_text


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="喵家档案 API", version="0.3.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    if (
        request.url.path.startswith("/api/auth")
        or request.url.path.startswith("/api/cats")
        or request.url.path.startswith("/api/families")
        or request.url.path.startswith("/api/reminders")
    ):
        return JSONResponse(status_code=400, content={"detail": "提交的资料格式不正确。"})
    return await request_validation_exception_handler(request, exc)


def today_from(value: str | None) -> date:
    if value is None or value == "":
        return date.today()
    text = parse_date_text(value, "日期", required=True)
    assert text is not None
    return date.fromisoformat(text)


def call(action):
    try:
        return action()
    except InputError as error:
        raise HTTPException(status_code=error.status, detail=error.message) from error


def require_user(authorization: Annotated[str | None, Header()] = None) -> dict[str, str]:
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="请先登录。")
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="请先登录。")
    try:
        user = user_from_token(token)
    except InputError as error:
        raise HTTPException(status_code=error.status, detail=error.message) from error
    user["token"] = token
    return user


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/message")
def get_message() -> dict[str, str]:
    return {"message": "喵家档案后端连接成功"}


@app.post("/api/auth/register")
def register(body: dict = Body(...)) -> dict:
    return call(lambda: register_user(body))


@app.post("/api/auth/login")
def login(body: dict = Body(...)) -> dict:
    return call(lambda: login_user(body))


@app.post("/api/auth/logout", status_code=204)
def logout(user: Annotated[dict[str, str], Depends(require_user)]) -> None:
    logout_user(user["token"])


@app.get("/api/auth/me")
def me(user: Annotated[dict[str, str], Depends(require_user)]) -> dict[str, str]:
    return {"id": user["id"], "username": user["username"], "nickname": user.get("nickname", "")}


@app.patch("/api/auth/me")
def patch_me(user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict[str, str]:
    return call(lambda: update_user_profile(user["id"], body))


@app.get("/api/families")
def families(user: Annotated[dict[str, str], Depends(require_user)]) -> list[dict]:
    return list_families(user["id"])


@app.post("/api/families")
def add_family(user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: create_family(user["id"], body))


@app.patch("/api/families/{family_id}")
def patch_family(family_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: update_family(user["id"], family_id, body))


@app.delete("/api/families/{family_id}", status_code=204)
def remove_family(family_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> None:
    call(lambda: delete_family(user["id"], family_id))


@app.get("/api/cats")
def cats(user: Annotated[dict[str, str], Depends(require_user)], familyId: str | None = None) -> list[dict]:
    return call(lambda: list_cats(user["id"], familyId))


@app.post("/api/cats")
def add_cat(user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: create_cat(user["id"], body, date.today()))


@app.post("/api/cats/claim")
def claim(user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: claim_cat(user["id"], body, date.today()))


@app.get("/api/cats/{cat_id}")
def one_cat(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> dict:
    return call(lambda: get_cat(user["id"], cat_id))


@app.patch("/api/cats/{cat_id}")
def patch_cat(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: update_cat(user["id"], cat_id, body, date.today()))


@app.delete("/api/cats/{cat_id}", status_code=204)
def remove_cat(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> None:
    call(lambda: delete_cat(user["id"], cat_id))


@app.get("/api/cats/{cat_id}/weights")
def weights(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> list[dict]:
    return call(lambda: list_weights(user["id"], cat_id))


@app.post("/api/cats/{cat_id}/weights")
def add_weight(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: save_weight(user["id"], cat_id, body, date.today()))


@app.patch("/api/cats/{cat_id}/weights/{record_id}")
def patch_weight(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: save_weight(user["id"], cat_id, body, date.today(), record_id))


@app.delete("/api/cats/{cat_id}/weights/{record_id}", status_code=204)
def remove_weight(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> None:
    call(lambda: delete_weight(user["id"], cat_id, record_id))


@app.get("/api/cats/{cat_id}/vaccines")
def vaccines(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> list[dict]:
    return call(lambda: list_vaccines(user["id"], cat_id))


@app.post("/api/cats/{cat_id}/vaccines")
def add_vaccine(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: save_vaccine(user["id"], cat_id, body, date.today()))


@app.patch("/api/cats/{cat_id}/vaccines/{record_id}")
def patch_vaccine(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: save_vaccine(user["id"], cat_id, body, date.today(), record_id))


@app.delete("/api/cats/{cat_id}/vaccines/{record_id}", status_code=204)
def remove_vaccine(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> None:
    call(lambda: delete_vaccine(user["id"], cat_id, record_id))


@app.post("/api/cats/{cat_id}/vaccines/{record_id}/complete")
def complete_vaccine(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: complete_item("vaccines", "vaccine", user["id"], cat_id, record_id, body, date.today()))


@app.get("/api/cats/{cat_id}/dewormings")
def dewormings(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> list[dict]:
    return call(lambda: list_dewormings(user["id"], cat_id))


@app.post("/api/cats/{cat_id}/dewormings")
def add_deworming(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: save_deworming(user["id"], cat_id, body, date.today()))


@app.patch("/api/cats/{cat_id}/dewormings/{record_id}")
def patch_deworming(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: save_deworming(user["id"], cat_id, body, date.today(), record_id))


@app.delete("/api/cats/{cat_id}/dewormings/{record_id}", status_code=204)
def remove_deworming(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> None:
    call(lambda: delete_deworming(user["id"], cat_id, record_id))


@app.post("/api/cats/{cat_id}/dewormings/{record_id}/complete")
def complete_deworming(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: complete_item("dewormings", "deworm", user["id"], cat_id, record_id, body, date.today()))


@app.get("/api/cats/{cat_id}/visits")
def visits(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> list[dict]:
    return call(lambda: list_visits(user["id"], cat_id))


@app.post("/api/cats/{cat_id}/visits")
def add_visit(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: save_visit(user["id"], cat_id, body, date.today()))


@app.patch("/api/cats/{cat_id}/visits/{record_id}")
def patch_visit(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: save_visit(user["id"], cat_id, body, date.today(), record_id))


@app.delete("/api/cats/{cat_id}/visits/{record_id}", status_code=204)
def remove_visit(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> None:
    call(lambda: delete_visit(user["id"], cat_id, record_id))


@app.post("/api/cats/{cat_id}/visits/{record_id}/complete")
def complete_visit(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: complete_item("visits", "visit", user["id"], cat_id, record_id, body, date.today(), "follow_up_on"))


@app.get("/api/cats/{cat_id}/diets")
def diets(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> list[dict]:
    return call(lambda: list_diets(user["id"], cat_id))


@app.post("/api/cats/{cat_id}/diets")
def add_diet(cat_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: save_diet(user["id"], cat_id, body, date.today()))


@app.patch("/api/cats/{cat_id}/diets/{record_id}")
def patch_diet(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)], body: dict = Body(...)) -> dict:
    return call(lambda: save_diet(user["id"], cat_id, body, date.today(), record_id))


@app.delete("/api/cats/{cat_id}/diets/{record_id}", status_code=204)
def remove_diet(cat_id: str, record_id: str, user: Annotated[dict[str, str], Depends(require_user)]) -> None:
    call(lambda: delete_diet(user["id"], cat_id, record_id))


@app.get("/api/reminders")
def reminders(
    user: Annotated[dict[str, str], Depends(require_user)],
    today: str | None = None,
    catId: str | None = None,
    familyId: str | None = None,
) -> list[dict]:
    return call(lambda: list_reminders(user["id"], today_from(today), catId, familyId))
