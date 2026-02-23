import aiosqlite
import time
import os

DB_PATH = "game.db"

# Промокоды и их награды
PROMO_CODES = {
    "NK_RIEG": {"reward": 10000, "description": "Стартовый промокод", "max_uses": 99999},
    "CATCRYPTO": {"reward": 5000, "description": "Добро пожаловать", "max_uses": 99999},
    "MEOW2024": {"reward": 3000, "description": "Мяу-бонус", "max_uses": 99999},
}

# Апгрейды
UPGRADES = {
    "tap_power": {
        "name": "Сила лапки 🐾",
        "base_cost": 100,
        "cost_multiplier": 1.5,
        "base_value": 1,
        "value_per_level": 1,
    },
    "max_energy": {
        "name": "Макс. энергия ⚡",
        "base_cost": 200,
        "cost_multiplier": 1.6,
        "base_value": 500,
        "value_per_level": 100,
    },
    "energy_regen": {
        "name": "Регенерация 🔋",
        "base_cost": 150,
        "cost_multiplier": 1.5,
        "base_value": 1,
        "value_per_level": 1,
    },
    "passive_income": {
        "name": "Пассивный доход 💰",
        "base_cost": 500,
        "cost_multiplier": 2.0,
        "base_value": 0,
        "value_per_level": 5,
    },
}


class Database:
    def __init__(self):
        self.db_path = DB_PATH

    async def init(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT DEFAULT '',
                    first_name TEXT DEFAULT '',
                    coins INTEGER DEFAULT 0,
                    level INTEGER DEFAULT 1,
                    tap_power INTEGER DEFAULT 1,
                    tap_power_level INTEGER DEFAULT 0,
                    max_energy INTEGER DEFAULT 500,
                    max_energy_level INTEGER DEFAULT 0,
                    energy_regen INTEGER DEFAULT 1,
                    energy_regen_level INTEGER DEFAULT 0,
                    passive_income INTEGER DEFAULT 0,
                    passive_income_level INTEGER DEFAULT 0,
                    current_energy INTEGER DEFAULT 500,
                    last_energy_update REAL DEFAULT 0,
                    referrals_count INTEGER DEFAULT 0,
                    referrer_id INTEGER DEFAULT NULL,
                    created_at REAL DEFAULT 0
                )
            """)

            await db.execute("""
                CREATE TABLE IF NOT EXISTS promo_uses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    promo_code TEXT,
                    used_at REAL DEFAULT 0,
                    UNIQUE(user_id, promo_code)
                )
            """)

            await db.execute("""
                CREATE TABLE IF NOT EXISTS promo_stats (
                    promo_code TEXT PRIMARY KEY,
                    uses_count INTEGER DEFAULT 0
                )
            """)

            await db.commit()

    async def get_or_create_user(self, user_id: int, username: str, first_name: str):
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM users WHERE user_id = ?", (user_id,)
            )
            user = await cursor.fetchone()

            if not user:
                await db.execute(
                    """INSERT INTO users (user_id, username, first_name, created_at, last_energy_update)
                       VALUES (?, ?, ?, ?, ?)""",
                    (user_id, username, first_name, time.time(), time.time())
                )
                await db.commit()
                cursor = await db.execute(
                    "SELECT * FROM users WHERE user_id = ?", (user_id,)
                )
                user = await cursor.fetchone()

            return dict(user)

    async def get_user(self, user_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM users WHERE user_id = ?", (user_id,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_user_with_energy(self, user_id: int):
        """Получает пользователя с пересчитанной энергией"""
        user = await self.get_user(user_id)
        if not user:
            return None

        # Пересчитываем энергию
        now = time.time()
        elapsed = now - user["last_energy_update"]
        regen_per_sec = user["energy_regen"]
        recovered = int(elapsed * regen_per_sec)
        
        current_energy = min(
            user["current_energy"] + recovered,
            user["max_energy"]
        )

        if recovered > 0:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "UPDATE users SET current_energy = ?, last_energy_update = ? WHERE user_id = ?",
                    (current_energy, now, user_id)
                )
                await db.commit()
            user["current_energy"] = current_energy
            user["last_energy_update"] = now

        return user

    async def tap(self, user_id: int, taps: int):
        """Обрабатывает тапы, возвращает заработанные монеты"""
        user = await self.get_user_with_energy(user_id)
        if not user:
            return {"success": False, "message": "Пользователь не найден"}

        # Пересчитываем энергию на момент тапа
        energy = user["current_energy"]
        
        # Ограничиваем тапы по энергии
        max_taps = energy  # 1 тап = 1 энергия
        actual_taps = min(taps, max_taps)
        
        if actual_taps <= 0:
            return {"success": False, "message": "Нет энергии!", "energy": 0}

        earned = actual_taps * user["tap_power"]
        new_energy = energy - actual_taps
        new_coins = user["coins"] + earned

        # Проверяем повышение уровня
        new_level = self._calculate_level(new_coins)

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """UPDATE users SET coins = ?, current_energy = ?, level = ?,
                   last_energy_update = ? WHERE user_id = ?""",
                (new_coins, new_energy, new_level, time.time(), user_id)
            )
            await db.commit()

        return {
            "success": True,
            "earned": earned,
            "coins": new_coins,
            "energy": new_energy,
            "max_energy": user["max_energy"],
            "level": new_level,
        }

    async def collect_passive(self, user_id: int):
        """Собирает пассивный доход"""
        user = await self.get_user(user_id)
        if not user or user["passive_income"] == 0:
            return {"coins": user["coins"] if user else 0, "earned": 0}

        # Пассивный доход начисляется за время с последнего обновления
        now = time.time()
        elapsed = now - user["last_energy_update"]
        # Макс 8 часов офлайн
        elapsed = min(elapsed, 8 * 3600)
        earned = int(elapsed * user["passive_income"] / 60)  # монеты в минуту

        if earned > 0:
            new_coins = user["coins"] + earned
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "UPDATE users SET coins = ? WHERE user_id = ?",
                    (new_coins, user_id)
                )
                await db.commit()
            return {"coins": new_coins, "earned": earned}

        return {"coins": user["coins"], "earned": 0}

    async def upgrade(self, user_id: int, upgrade_type: str):
        """Покупает улучшение"""
        if upgrade_type not in UPGRADES:
            return {"success": False, "message": "Неизвестное улучшение"}

        user = await self.get_user(user_id)
        if not user:
            return {"success": False, "message": "Пользователь не найден"}

        upg = UPGRADES[upgrade_type]
        current_level = user[f"{upgrade_type}_level"]
        cost = int(upg["base_cost"] * (upg["cost_multiplier"] ** current_level))

        if user["coins"] < cost:
            return {
                "success": False,
                "message": f"Нужно {cost:,} монет!",
                "cost": cost,
                "coins": user["coins"]
            }

        new_level = current_level + 1
        new_value = upg["base_value"] + new_level * upg["value_per_level"]
        new_coins = user["coins"] - cost

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                f"""UPDATE users SET coins = ?, {upgrade_type} = ?, {upgrade_type}_level = ?
                    WHERE user_id = ?""",
                (new_coins, new_value, new_level, user_id)
            )
            await db.commit()

        next_cost = int(upg["base_cost"] * (upg["cost_multiplier"] ** new_level))

        return {
            "success": True,
            "upgrade": upgrade_type,
            "new_level": new_level,
            "new_value": new_value,
            "coins": new_coins,
            "next_cost": next_cost,
        }

    async def use_promo(self, user_id: int, code: str):
        """Активирует промокод"""
        code = code.upper()

        if code not in PROMO_CODES:
            return {"success": False, "message": "Неверный промокод!"}

        promo = PROMO_CODES[code]

        # Проверяем лимит использований
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row

            # Проверяем, использовал ли уже
            cursor = await db.execute(
                "SELECT * FROM promo_uses WHERE user_id = ? AND promo_code = ?",
                (user_id, code)
            )
            if await cursor.fetchone():
                return {"success": False, "message": "Ты уже использовал этот промокод!"}

            # Проверяем общее количество использований
            cursor = await db.execute(
                "SELECT uses_count FROM promo_stats WHERE promo_code = ?", (code,)
            )
            stats = await cursor.fetchone()
            uses = stats["uses_count"] if stats else 0

            if uses >= promo["max_uses"]:
                return {"success": False, "message": "Промокод больше не активен!"}

            # Начисляем награду
            reward = promo["reward"]
            await db.execute(
                "UPDATE users SET coins = coins + ? WHERE user_id = ?",
                (reward, user_id)
            )
            await db.execute(
                "INSERT INTO promo_uses (user_id, promo_code, used_at) VALUES (?, ?, ?)",
                (user_id, code, time.time())
            )
            await db.execute(
                """INSERT INTO promo_stats (promo_code, uses_count) VALUES (?, 1)
                   ON CONFLICT(promo_code) DO UPDATE SET uses_count = uses_count + 1""",
                (code,)
            )
            await db.commit()

        return {"success": True, "reward": reward}

    async def add_referral(self, referrer_id: int, new_user_id: int):
        """Начисляет бонус за реферала"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            # Проверяем, не был ли уже засчитан этот реферал
            cursor = await db.execute(
                "SELECT referrer_id FROM users WHERE user_id = ?", (new_user_id,)
            )
            row = await cursor.fetchone()
            if row and row["referrer_id"]:
                return False

            # Начисляем бонус рефереру
            await db.execute(
                """UPDATE users SET coins = coins + 5000, referrals_count = referrals_count + 1
                   WHERE user_id = ?""",
                (referrer_id,)
            )
            # Записываем реферера новому пользователю
            await db.execute(
                "UPDATE users SET referrer_id = ? WHERE user_id = ?",
                (referrer_id, new_user_id)
            )
            await db.commit()
        return True

    async def get_leaderboard(self, limit: int = 10):
        """Топ игроков"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """SELECT user_id, first_name, username, coins, level
                   FROM users ORDER BY coins DESC LIMIT ?""",
                (limit,)
            )
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]

    def _calculate_level(self, coins: int) -> int:
        """Вычисляет уровень по монетам"""
        thresholds = [
            0, 1000, 5000, 15000, 50000, 150000,
            500000, 1500000, 5000000, 15000000, 50000000
        ]
        level = 1
        for i, t in enumerate(thresholds):
            if coins >= t:
                level = i + 1
        return min(level, len(thresholds))

    def get_upgrade_info(self, user: dict) -> dict:
        """Возвращает информацию об апгрейдах для фронта"""
        result = {}
        for key, upg in UPGRADES.items():
            current_level = user[f"{key}_level"]
            cost = int(upg["base_cost"] * (upg["cost_multiplier"] ** current_level))
            result[key] = {
                "name": upg["name"],
                "current_level": current_level,
                "current_value": user[key],
                "next_cost": cost,
            }
        return result
