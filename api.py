from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import hmac
import hashlib
import json
import time
from urllib.parse import unquote, parse_qs
from database import Database
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()
db = Database()
BOT_TOKEN = os.getenv("BOT_TOKEN")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def verify_telegram_data(init_data: str) -> dict | None:
    """Проверяет подпись Telegram WebApp"""
    try:
        parsed = parse_qs(init_data)
        data_dict = {k: v[0] for k, v in parsed.items()}
        
        received_hash = data_dict.pop("hash", "")
        data_check_string = "\n".join(
            f"{k}={v}" for k, v in sorted(data_dict.items())
        )

        secret_key = hmac.new(
            b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256
        ).digest()
        
        expected_hash = hmac.new(
            secret_key, data_check_string.encode(), hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(expected_hash, received_hash):
            return None

        # Парсим пользователя
        user_str = data_dict.get("user", "{}")
        user = json.loads(unquote(user_str))
        return user
    except Exception as e:
        print(f"Verify error: {e}")
        return None


async def get_user_from_request(request: Request) -> dict:
    """Достаёт пользователя из заголовка init_data"""
    init_data = request.headers.get("X-Init-Data", "")
    
    # В режиме разработки можно передавать user_id напрямую
    if os.getenv("DEV_MODE") == "true":
        dev_user_id = request.headers.get("X-Dev-User-Id")
        if dev_user_id:
            return {"id": int(dev_user_id), "first_name": "Dev", "username": "dev"}
    
    user = verify_telegram_data(init_data)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user


@app.on_event("startup")
async def startup():
    await db.init()


@app.get("/api/user")
async def get_user(request: Request):
    """Получить данные пользователя"""
    tg_user = await get_user_from_request(request)
    user = await db.get_or_create_user(
        user_id=tg_user["id"],
        username=tg_user.get("username", ""),
        first_name=tg_user.get("first_name", "")
    )
    user_with_energy = await db.get_user_with_energy(tg_user["id"])
    upgrades = db.get_upgrade_info(user_with_energy)

    # Пассивный доход при заходе
    passive = await db.collect_passive(tg_user["id"])
    user_with_energy["coins"] = passive["coins"]

    return {
        "user": user_with_energy,
        "upgrades": upgrades,
        "passive_earned": passive["earned"],
    }


class TapRequest(BaseModel):
    taps: int


@app.post("/api/tap")
async def tap(request: Request, body: TapRequest):
    """Обработка тапов"""
    if body.taps <= 0 or body.taps > 200:
        raise HTTPException(status_code=400, detail="Invalid taps count")

    tg_user = await get_user_from_request(request)
    result = await db.tap(tg_user["id"], body.taps)
    return result


class UpgradeRequest(BaseModel):
    upgrade_type: str


@app.post("/api/upgrade")
async def upgrade(request: Request, body: UpgradeRequest):
    """Покупка улучшения"""
    tg_user = await get_user_from_request(request)
    result = await db.upgrade(tg_user["id"], body.upgrade_type)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result


class PromoRequest(BaseModel):
    code: str


@app.post("/api/promo")
async def use_promo(request: Request, body: PromoRequest):
    """Активация промокода"""
    tg_user = await get_user_from_request(request)
    result = await db.use_promo(tg_user["id"], body.code)
    return result


@app.get("/api/leaderboard")
async def leaderboard():
    """Топ игроков"""
    data = await db.get_leaderboard(20)
    return {"leaderboard": data}


@app.get("/health")
async def health():
    return {"status": "ok", "time": time.time()}
