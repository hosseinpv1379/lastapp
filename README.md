# 🤖 ArminBot — ربات فروشگاهی 3x-ui

ربات تلگرام production-grade برای فروش سرویس VPN از طریق پنل **3x-ui**.
با معماری تمیز، async کامل، **MySQL 8**، Redis و Docker Compose.

---

## 🏛 معماری (ASCII)

```
┌───────────────────────────────────────────────────────────────────┐
│                         Telegram Update                            │
└───────────────┬───────────────────────────────────────────────────┘
                ▼
┌───────────────────────────────────────────────────────────────────┐
│  middlewares: auth → rate_limit → logging                          │
└───────────────┬───────────────────────────────────────────────────┘
                ▼
┌──────────────────────────┐     ┌──────────────────────────┐
│   handlers/user/*.py     │     │   handlers/admin/*.py    │
└───────────┬──────────────┘     └────────────┬─────────────┘
            │                                 │
            ▼                                 ▼
┌───────────────────────────────────────────────────────────────────┐
│   services/  (user · order · panel · payment · notification)      │
└───────┬──────────────────┬──────────────────┬─────────────────────┘
        │                  │                  │
        ▼                  ▼                  ▼
┌───────────────┐   ┌───────────────┐  ┌──────────────────────┐
│ repositories/ │   │ api/xui_client │  │ PaymentStrategies    │
└──────┬────────┘   └───────┬───────┘  └──────────────────────┘
       ▼                    ▼
┌───────────────┐   ┌───────────────┐
│   MySQL 8     │   │   3x-ui Panel │
│  (aiomysql)   │   │   (aiohttp)   │
└───────────────┘   └───────────────┘

        Redis: FSM · rate-limit · session cookies · hot cache
        APScheduler: expiry check · mark_expired
        aiohttp healthcheck on :8080/health
```

---

## 🚀 راه‌اندازی سریع

### با Docker (توصیه‌شده)

```bash
cp .env.example .env
# سپس مقادیر را تنظیم کنید (bot token, mysql password, Fernet key, ...)

# تولید Fernet key:
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

docker compose up -d --build
docker compose logs -f bot
```

### بدون Docker (توسعه محلی)

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

cp .env.example .env
# متغیرها را تنظیم کنید

alembic upgrade head
python -m bot.main
```

---

## 📁 ساختار پروژه

```
bot/
  core/        config · database · redis · exceptions · security · health
  domain/      enums · models · schemas
  repositories/  لایه دسترسی به داده (async)
  services/    منطق کسب‌وکار (UserService, OrderService, ...)
  api/         XUIClient (3x-ui)
  handlers/    user/ + admin/ + common + messages
  keyboards/   user_kb + admin_kb
  middlewares/ auth · rate_limit · logging
  utils/       paginator · formatter · validator
  main.py      نقطهٔ ورود
alembic/        migrations
tests/          pytest
```

---

## 🔑 متغیرهای محیطی

| گروه | متغیر | توضیحات |
| --- | --- | --- |
| Bot | `BOT_TOKEN` | توکن دریافت‌شده از BotFather |
| Bot | `BOT_USERNAME` | یوزرنیم ربات (برای لینک رفرال) |
| Bot | `BOT_LANGUAGE` | `fa` یا `en` |
| Bot | `SUPERADMIN_IDS` | شناسه‌های عددی ادمین‌های اصلی با کاما |
| DB | `MYSQL_HOST/PORT/DB/USER/PASSWORD` | اتصال MySQL |
| DB | `MYSQL_ROOT_PASSWORD` | رمز روت (فقط برای healthcheck و اتصال اولیه کانتینر) |
| DB | `DB_POOL_MIN/MAX` | اندازه connection-pool |
| Redis | `REDIS_HOST/PORT/DB/PASSWORD` | اتصال Redis |
| Security | `FERNET_KEY` | برای رمزگذاری پسورد پنل‌ها |
| Security | `HMAC_SECRET` | برای امضای callback_data |
| Payment | `CARD_NUMBER/HOLDER` | شماره کارت کارت‌به‌کارت |
| Payment | `CRYPTO_PROVIDER/API_KEY` | ارائه‌دهنده رمزارزی (اختیاری) |
| Ops | `LOG_LEVEL` | `DEBUG/INFO/WARNING/ERROR` |
| Ops | `SENTRY_DSN` | DSN سنتری (اختیاری) |
| Ops | `HEALTHCHECK_PORT` | پورت endpoint `/health` |

---

## 🔌 سازگاری API پنل 3x-ui

این ربات با API نسخه‌های جدید 3x-ui (پس از merge قابلیت REST) کار می‌کند.

نقاط پایانی استفاده‌شده (نسبی به `https://HOST:PORT{panel_path}`):

- `POST login`
- `POST panel/api/inbounds/list`
- `GET  panel/api/inbounds/get/{id}`
- `POST panel/api/inbounds/addClient`
- `POST panel/api/inbounds/updateClient/{uuid}`
- `POST panel/api/inbounds/{id}/delClient/{uuid}`
- `POST panel/api/inbounds/{id}/resetClientTraffic/{email}`
- `GET  panel/api/inbounds/getClientTraffics/{email}`
- `GET  panel/api/inbounds/getClientTrafficsById/{uuid}`
- `POST server/status`

مرجع: https://www.postman.com/hsanaei/3x-ui/documentation/q1l5l0u/3x-ui

> اگر نسخهٔ پنل شما مسیرها را متفاوت دارد، فقط `bot/api/xui_client.py` را ویرایش کنید.

---

## 🧪 تست

```bash
pytest -q
# با پوشش:
pytest --cov=bot --cov-report=term-missing
```

---

## 🛡 امنیت

- پسورد پنل‌ها در DB با **Fernet** رمز می‌شود (`FERNET_KEY`).
- تمام `callback_data` حساس با HMAC قابل امضا هستند (`sign_payload` در `core/security.py`).
- نقش کاربر همیشه از DB خوانده می‌شود (نه از کش).
- لاگ‌ها حاوی هیچ رازی نیستند (Loguru + filters).
- Sentry اختیاری برای ردگیری خطا.

---

## 📜 مجوز

MIT © ArminBot Team
