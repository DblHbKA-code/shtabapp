"""Журнал действий: каждое успешное изменение через API записывается (кто, что, когда)."""

import logging

from django.urls import Resolver404, resolve

from .models import AuditLog

logger = logging.getLogger(__name__)

CHANGING = {'POST', 'PUT', 'PATCH', 'DELETE'}

# (имя маршрута, метод) -> понятное название; для остальных берётся имя маршрута
LABELS = {
    'squad-list': 'Создан отряд',
    'squad-detail': 'Изменён отряд',
    'squad-emblem': 'Эмблема отряда',
    'squad-members': 'Добавлен боец в отряд (выдан аккаунт)',
    'membership-detail': 'Изменена должность или исключён из отряда',
    'hq-position-list': 'Назначена должность в Штабе',
    'hq-position-detail': 'Изменена или снята должность в Штабе',
    'user-list': 'Выдан аккаунт без отряда',
    'user-detail': 'Изменён профиль пользователя',
    'user-reset-password': 'Сброшен пароль',
    'user-transfer': 'Перевод в другой отряд',
    'change_password': 'Смена пароля',
    'me': 'Изменён свой профиль',
    'event-list': 'Создано мероприятие',
    'event-detail': 'Изменено или удалено мероприятие',
    'event-submit': 'Мероприятие отправлено на согласование',
    'event-approve': 'Мероприятие согласовано',
    'event-reject': 'Мероприятие отклонено',
    'event-cancel': 'Мероприятие отменено',
    'event-participants': 'Заявлены участники',
    'event-remove-participant': 'Убран участник',
    'event-attendance': 'Отмечено присутствие',
    'event-tasks': 'Создана задача',
    'event-task-detail': 'Изменена или удалена задача',
    'report-detail': 'Изменён отчёт',
    'report-submit': 'Отчёт сдан',
    'report-accept': 'Отчёт принят',
    'report-return': 'Отчёт возвращён на доработку',
    'adjust_points': 'Начислены или списаны баллы',
}

SKIP = {'token_refresh', 'token_obtain'}


def _label(match, method: str) -> str:
    name = match.url_name or match.route
    return LABELS.get(name) or f'{method} {name}'


class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.method in CHANGING and request.path.startswith('/api/') and response.status_code < 400:
            try:
                self._record(request, response)
            except Exception:  # noqa: BLE001 - действие уже выполнено, сбой журнала его не отменяет
                logger.exception('не удалось записать журнал действий')
        return response

    def _record(self, request, response) -> None:
        try:
            match = resolve(request.path_info)
        except Resolver404:
            return
        if (match.url_name or '') in SKIP or request.path.startswith('/api/notifications/'):
            return
        user = getattr(request, 'user', None)
        actor = user if getattr(user, 'is_authenticated', False) else None
        AuditLog.objects.create(
            actor=actor,
            actor_name=(actor.full_name if actor else '')[:300],
            label=_label(match, request.method)[:200],
            method=request.method,
            path=request.path[:300],
            status_code=response.status_code,
        )
