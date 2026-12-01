"""Проверка живости для Docker и мониторинга: приложение отвечает и база доступна."""

from django.db import connection
from django.http import JsonResponse


def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
    except Exception:  # noqa: BLE001 - любая ошибка базы = нездоров
        return JsonResponse({'ok': False, 'db': False}, status=503)
    return JsonResponse({'ok': True})
