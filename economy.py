import json
import os
import asyncio
import time

DATA_FILE = os.path.join(os.path.dirname(__file__), "economy.json")
STARTING_BALANCE = 1000
DAILY_AMOUNT = 200
DAILY_COOLDOWN = 24 * 60 * 60  # 24 giờ tính bằng giây

_lock = asyncio.Lock()


def _load():
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return {}


def _save(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


async def get_balance(user_id: int) -> int:
    async with _lock:
        data = _load()
        user = data.get(str(user_id))
        if user is None:
            return STARTING_BALANCE
        return user.get("balance", STARTING_BALANCE)


async def change_balance(user_id: int, amount: int) -> int:
    """Cộng (hoặc trừ nếu amount âm) vào số dư, trả về số dư mới."""
    async with _lock:
        data = _load()
        key = str(user_id)
        user = data.setdefault(key, {"balance": STARTING_BALANCE, "last_daily": 0})
        if "balance" not in user:
            user["balance"] = STARTING_BALANCE
        user["balance"] = max(0, user["balance"] + amount)
        _save(data)
        return user["balance"]


async def claim_daily(user_id: int):
    """Trả về (thành công: bool, số tiền hoặc thời gian còn lại tính bằng giây)."""
    async with _lock:
        data = _load()
        key = str(user_id)
        user = data.setdefault(key, {"balance": STARTING_BALANCE, "last_daily": 0})
        now = time.time()
        last = user.get("last_daily", 0)
        if now - last < DAILY_COOLDOWN:
            remaining = int(DAILY_COOLDOWN - (now - last))
            return False, remaining
        user["balance"] = user.get("balance", STARTING_BALANCE) + DAILY_AMOUNT
        user["last_daily"] = now
        _save(data)
        return True, DAILY_AMOUNT


async def leaderboard(limit: int = 10):
    async with _lock:
        data = _load()
        entries = [(int(uid), u.get("balance", STARTING_BALANCE)) for uid, u in data.items()]
        entries.sort(key=lambda x: x[1], reverse=True)
        return entries[:limit]
