# StealthVPN — статус деплоя и runbook сервера

## Сервер 167.71.74.220

| Роль | URL / порт | Примечание |
|------|------------|------------|
| Marzban (панель) | http://alexhosting.ru (80 → 8000) | Nginx проксирует на Marzban |
| StealthVPN API | http://vpn.alexhosting.ru (80 → 8001) | Nginx проксирует на backend |
| Xray VLESS-Reality | порт **443** | Слушает напрямую (без nginx) |
| Xray Shadowsocks | порт 1080 | Для обратной совместимости |

**Почему только HTTP (80):** порт 443 отдан Xray для VLESS-Reality (маскировка под TLS). Панель и API работают по HTTP на порту 80.

**Платёжная политика:** принимается только криптовалюта или P2P (через Cryptomus); карта/платёжные реквизиты плательщика оператору не видны.

---

## Конфиги в репозитории (reference)

- **deploy/nginx-marzban-alexhosting.conf** — Nginx для alexhosting.ru (Marzban). На сервере: `/etc/nginx/sites-available/marzban-alexhosting`, симлинк в `sites-enabled`.
- **deploy/nginx-stealthvpn.conf** — Nginx для vpn.alexhosting.ru. На сервере: `/etc/nginx/sites-available/stealthvpn`, симлинк в `sites-enabled`.
- **deploy/xray-vless-reality-inbound.json** — фрагмент для добавления в `xray_config.json` на сервере (inbound VLESS_REALITY). Полный конфиг лежит на сервере: `/var/lib/marzban/xray_config.json`.

---

## Runbook: Marzban + VLESS-Reality

### 1. Ключи x25519 (если пересоздаёте Reality)

На сервере в каталоге с docker-compose Marzban (например `/opt/marzban`):

```bash
docker exec marzban-marzban-1 xray x25519
```

Сохранить **Private Key** (в xray_config) и **Public Key** (клиентам подставляет Marzban).

### 2. Xray: добавить inbound VLESS_REALITY

Файл на сервере: `/var/lib/marzban/xray_config.json`. В массив `inbounds` добавить блок из **deploy/xray-vless-reality-inbound.json**, подставив свой `privateKey`. Убедиться, что порт 443 свободен (не занят nginx).

### 3. Применить конфиг Marzban

```bash
marzban restart
marzban logs   # проверить, что Xray стартовал без ошибок
```

### 4. Уровень логов Xray (анонимность)

В `.env` Marzban (например `/opt/marzban/.env`) выставить:

```ini
XRAY_LOG_LEVEL=none
```

Так логи Xray отключены (максимальная анонимность). После изменения перезапустить Marzban при необходимости: `marzban restart`. В бэкенде выставить `LOG_LEVEL=WARNING` в `.env` для уменьшения детализации логов.

### 5. Nginx (обновить конфиги с репозитория)

```bash
# Скопировать конфиги из репо в /etc/nginx/sites-available/
sudo cp deploy/nginx-marzban-alexhosting.conf /etc/nginx/sites-available/marzban-alexhosting
sudo cp deploy/nginx-stealthvpn.conf /etc/nginx/sites-available/stealthvpn
sudo ln -sf /etc/nginx/sites-available/marzban-alexhosting /etc/nginx/sites-enabled/
sudo ln -sf /etc/nginx/sites-available/stealthvpn /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

---

## Marzban: админ и токен

### Создать админа (если в панели никого нет)

На сервере:

```bash
marzban cli admin create -u admin
# Ввести пароль дважды, Is sudo [y/N]: N, Telegram ID и Discord — пусто (Enter).
```

Неинтерактивно (если нужно из скрипта):

```bash
printf 'N\nYOUR_PASSWORD\nYOUR_PASSWORD\n\n\n' | marzban cli admin create -u admin
```

### Получить токен для API / панели

Токен нужен для `MARZBAN_ADMIN_TOKEN` в бэкенде и (при необходимости) для входа в веб-панель при ошибке React #31.

**Через внешний URL (form-urlencoded, не JSON):**

```bash
curl -s -X POST "http://alexhosting.ru/api/admin/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=YOUR_PASSWORD"
```

Ответ: `{"access_token":"...", "token_type":"bearer"}`. Скопировать `access_token`.

**С сервера (если нужен запасной вариант):**

```bash
curl -s -X POST "http://127.0.0.1:8000/api/admin/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=YOUR_PASSWORD"
```

Скрипт в репо: **scripts/marzban_get_token.sh** (можно запускать на сервере с паролем аргументом).

### Вход в панель при ошибке React #31

Если при логине в http://alexhosting.ru появляется ошибка «Objects are not valid as a React child»:

1. Получить токен (команда curl выше).
2. Открыть http://alexhosting.ru → F12 → Console.
3. Выполнить: `localStorage.setItem("token", "ВСТАВИТЬ_ACCESS_TOKEN"); location.reload();`

---

## Backend (StealthVPN) на сервере

- **Код:** например `/root/stealthvpn/` (или свой путь).
- **API:** http://vpn.alexhosting.ru (порт 8001 за nginx).
- **Сервисы:** PostgreSQL, Redis, Backend (uvicorn 8001), Telegram Bot.

В `.env` на сервере:

- **MARZBAN_API_URL** — базовый URL API Marzban без завершающего слеша, например: `http://alexhosting.ru/api` (подписки будут вида `http://alexhosting.ru/api/sub/username`).
- **MARZBAN_ADMIN_TOKEN** — токен из `POST /api/admin/token` (см. выше).
- **WEBHOOK_BASE_URL** — `http://vpn.alexhosting.ru` (для Cryptomus webhook).

---

## Cryptomus webhook

В Cryptomus URL callback задаётся при создании платежа (параметр `url_callback`). В проекте используется **WEBHOOK_BASE_URL** → `{WEBHOOK_BASE_URL}/webhooks/cryptomus`. Подпись проверяется по **CRYPTOMUS_API_KEY**.

---

## Проверка цикла

1. Telegram: `/start` → «Купить подписку» → тариф → валюта → оплата.
2. После оплаты webhook создаёт подписку в Marzban (пользователь с VLESS + inbound VLESS_REALITY).
3. «Мой профиль» — ссылка на подписку (VLESS-Reality). Импорт в v2rayNG / V2Box.
4. Проверка IP на 2ip.ru — должен быть IP сервера.

---

## Git: пуш с сервера

Код на сервере лежит в `/root/stealthvpn` (в т.ч. `.git`). Чтобы пушить с сервера в свой репозиторий и держать базу актуальной:

```bash
ssh root@167.71.74.220
cd /root/stealthvpn
# Один раз добавить remote (подставьте свой URL):
git remote add origin https://github.com/USER/VPN.git
# или: git remote add origin git@github.com:USER/VPN.git
git push -u origin main
```

Дальше после правок на сервере или после rsync с локальной машины:

```bash
cd /root/stealthvpn && git add -A && git status
# при необходимости: git commit -am "описание" && git push
```

---

## Исправления, зафиксированные в коде

- FastAPI: в маршрутах используется `Depends(get_db)`.
- Webhook: `AsyncSessionLocal` в `webhooks.py`.
- Marzban: создание пользователей по умолчанию — VLESS + flow xtls-rprx-vision, inbound VLESS_REALITY (см. README и backend/services/marzban.py).
- Nginx: для Marzban отдельный `location /api/` без WebSocket-заголовков, чтобы тело POST доходило до Marzban.
