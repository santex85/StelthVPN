#!/bin/bash
# Получить токен Marzban для API или входа в панель.
#
# Извне (рекомендуется): запрос к http://alexhosting.ru — обязательно form-urlencoded, не JSON:
#   curl -s -X POST "http://alexhosting.ru/api/admin/token" \
#     -H "Content-Type: application/x-www-form-urlencoded" \
#     -d "username=admin&password=YOUR_PASSWORD"
#
# На сервере (этот скрипт):
#   ./scripts/marzban_get_token.sh
#   ./scripts/marzban_get_token.sh "другой_пароль"
#   ssh root@167.71.74.220 'bash -s' < scripts/marzban_get_token.sh

USER="${MARZBAN_USER:-admin}"
PASS="${MARZBAN_PASS:-AdminPass2025!}"

if [ -n "$1" ]; then
  PASS="$1"
fi

curl -s -X POST "http://127.0.0.1:8000/api/admin/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=${USER}&password=${PASS}"

echo ""
