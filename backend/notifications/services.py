"""Отправка уведомлений: запись в ленту + Web Push на подписанные устройства.

Push отправляется в фоновом потоке после фиксации транзакции, чтобы запрос
пользователя не ждал сотни push-сервисов. Без VAPID-ключей push просто не уходит
(лента внутри системы работает всегда).
"""

import json
import logging
import threading

from django.conf import settings
from django.db import IntegrityError, transaction

from .models import Notification, PushSubscription

log = logging.getLogger(__name__)


def push_enabled() -> bool:
    return bool(settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY)


def _vapid():
    from py_vapid import Vapid01

    # from_raw сам декодирует base64url: передаём строку ключа как есть
    return Vapid01.from_raw(settings.VAPID_PRIVATE_KEY.encode())


def _send_push(subscription_ids: list[int], payload: dict) -> None:
    from pywebpush import WebPushException, webpush

    vapid = _vapid()
    for sub in PushSubscription.objects.filter(id__in=subscription_ids):
        try:
            webpush(
                subscription_info={'endpoint': sub.endpoint, 'keys': {'p256dh': sub.p256dh, 'auth': sub.auth}},
                data=json.dumps(payload, ensure_ascii=False),
                vapid_private_key=vapid,
                vapid_claims={'sub': settings.VAPID_SUBJECT},
                ttl=24 * 3600,
            )
        except WebPushException as exc:
            status = getattr(exc.response, 'status_code', None)
            if status in (404, 410):  # подписка больше не действует
                sub.delete()
            else:
                log.warning('push не доставлен: %s', exc)
        except Exception:  # noqa: BLE001 - уведомление не должно ронять запрос
            log.exception('ошибка отправки push')


def notify(users, kind: str, title: str, body: str = '', url: str = '', key: str = '') -> int:
    """Уведомить пользователей. Возвращает число созданных уведомлений.

    key - защита от повторов: для одного пользователя уведомление с тем же ключом
    создаётся только один раз (напоминания по расписанию).
    """
    user_ids = {u if isinstance(u, int) else u.pk for u in users}
    if not user_ids:
        return 0
    if key:
        user_ids -= set(Notification.objects.filter(key=key, user_id__in=user_ids).values_list('user_id', flat=True))
    created = []
    for uid in user_ids:
        try:
            with transaction.atomic():
                created.append(Notification.objects.create(
                    user_id=uid, kind=kind, title=title[:200], body=body[:500], url=url, key=key,
                ))
        except IntegrityError:  # параллельно уже создали с тем же ключом
            continue

    if created and push_enabled():
        subs = list(PushSubscription.objects.filter(user_id__in=[n.user_id for n in created])
                    .values_list('id', flat=True))
        if subs:
            payload = {'title': title, 'body': body, 'url': url or '/', 'tag': key or kind}
            transaction.on_commit(
                lambda: threading.Thread(target=_send_push, args=(subs, payload), daemon=True).start()
            )
    return len(created)
