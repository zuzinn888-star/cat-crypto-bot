# 🐱 Cat Crypto: Tap Empire — Инструкция по запуску

## 📁 Структура проекта
```
cat_crypto_bot/
├── bot.py          — Telegram бот
├── api.py          — API сервер (FastAPI)
├── database.py     — База данных и игровая логика
├── start.py        — Запускает бот + API вместе
├── index.html      — Фронтенд игры (мини-апп)
├── requirements.txt
├── railway.toml    — Конфиг для Railway хостинга
├── .env.example    — Шаблон переменных окружения
└── .gitignore
```

---

## 🚀 ШАГ 1 — Создай бота в Telegram

1. Открой [@BotFather](https://t.me/BotFather) в Telegram
2. Напиши `/newbot`
3. Придумай имя и username для бота
4. Скопируй **токен** (выглядит как `1234567890:AAF...`)
5. Напиши `/setmenubutton` → выбери своего бота → введи текст `🐱 Играть` → введи URL фронтенда (после деплоя)

---

## 🚀 ШАГ 2 — Задеплой фронтенд на Vercel (бесплатно)

1. Зайди на [vercel.com](https://vercel.com), войди через GitHub
2. Нажми **Add New → Project**
3. Перетащи папку с `index.html` или создай репозиторий на GitHub и подключи
4. Vercel автоматически задеплоит
5. **Скопируй URL** (например `https://cat-crypto.vercel.app`)
6. В файле `index.html` замени:
   - `YOUR_RAILWAY_API_URL` → твой URL Railway (добавишь на шаге 4)
   - `YOUR_BOT_USERNAME` → username твоего бота (без @)

---

## 🚀 ШАГ 3 — Загрузи код на GitHub

```bash
# В папке проекта (в терминале VS Code)
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/ТВОЙ_ЮЗЕРНЕЙМ/cat-crypto-bot.git
git push -u origin main
```

---

## 🚀 ШАГ 4 — Задеплой на Railway (бесплатно, 24/7)

1. Зайди на [railway.app](https://railway.app), войди через GitHub
2. Нажми **New Project → Deploy from GitHub repo**
3. Выбери свой репозиторий
4. Нажми **Variables** и добавь переменные:
   - `BOT_TOKEN` = токен от BotFather
   - `WEBAPP_URL` = URL твоего Vercel сайта
   - `DEV_MODE` = false
5. Railway сам установит зависимости и запустит бот!
6. Скопируй **URL Railway** (нужен для фронтенда)

---

## 🚀 ШАГ 5 — Финальная настройка

После получения Railway URL:
1. В `index.html` замени `YOUR_RAILWAY_API_URL` на реальный URL
2. Обнови деплой на Vercel (просто запушь изменения в GitHub)
3. В BotFather настрой кнопку меню с URL Vercel

---

## 🎮 Игровые механики

### Промокоды
Промокоды задаются в `database.py` в словаре `PROMO_CODES`:
```python
PROMO_CODES = {
    "NK_RIEG": {"reward": 10000, "description": "Стартовый", "max_uses": 99999},
    # Добавляй свои сюда!
}
```

### Апгрейды
Все параметры апгрейдов в `database.py` в словаре `UPGRADES`.

---

## 🛠️ Локальный запуск для тестирования

```bash
# Установи зависимости
pip install -r requirements.txt

# Создай файл .env (скопируй из .env.example)
cp .env.example .env
# Заполни токен бота

# Запусти API
python api.py

# В другом терминале — запусти бота
python bot.py

# Открой index.html в браузере для тестирования фронтенда
# (в DEV_MODE=true не нужен Telegram)
```

---

## ❓ Частые вопросы

**Q: Бот не отвечает?**
A: Проверь что токен правильный и Railway запущен

**Q: Игра не открывается?**
A: Убедись что WEBAPP_URL правильный и HTTPS

**Q: Монеты не сохраняются?**
A: Убедись что Railway URL правильно указан в index.html
