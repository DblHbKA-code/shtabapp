"""Оповещение администратора о сбое: проверяет /api/health/ и пишет, когда сайт упал и когда ожил."""

import json
import urllib.parse
import urllib.request

FAILS_BEFORE_ALERT = 3  # подряд неудачных проверок, чтобы не тревожить из-за одного сбоя сети


def is_healthy(url: str, timeout: int = 10) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:  # noqa: S310 - адрес из настроек
            return response.status == 200
    except Exception:  # noqa: BLE001 - любая ошибка означает «не здоров»
        return False


def send_alert(text: str, webhook: str = '', telegram_token: str = '', telegram_chat: str = '') -> bool:
    """Отправляет текст: на webhook (POST, подходит ntfy.sh) и/или в Telegram. True, если куда-то ушло."""
    sent = False
    if webhook:
        request = urllib.request.Request(webhook, data=text.encode('utf-8'), method='POST')
        urllib.request.urlopen(request, timeout=10)  # noqa: S310
        sent = True
    if telegram_token and telegram_chat:
        data = urllib.parse.urlencode({'chat_id': telegram_chat, 'text': text}).encode()
        url = f'https://api.telegram.org/bot{telegram_token}/sendMessage'
        urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=10)  # noqa: S310
        sent = True
    return sent


class Watcher:
    """Помнит состояние: сообщает о падении после нескольких неудач и о восстановлении."""

    def __init__(self, notify, fails_before_alert: int = FAILS_BEFORE_ALERT):
        self.notify = notify
        self.limit = fails_before_alert
        self.fails = 0
        self.down = False

    def check(self, healthy: bool) -> None:
        if healthy:
            if self.down:
                self.notify('Сайт Штаба снова работает.')
            self.fails, self.down = 0, False
            return
        self.fails += 1
        if self.fails >= self.limit and not self.down:
            self.down = True
            self.notify('Сайт Штаба не отвечает. Проверьте сервер: docker compose ps, docker compose logs.')
