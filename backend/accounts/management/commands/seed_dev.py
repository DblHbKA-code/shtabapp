"""Тестовые пользователи для локальной разработки. Не запускать на продакшене.

Пароли не хранятся в коде. Их можно задать переменными окружения
DEV_ADMIN_PASSWORD и DEV_BOEC_PASSWORD (например, в backend/.env);
если переменная не задана, пароль генерируется и печатается в консоль.
"""

import os
import secrets
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User

DEV_USERS = [
    # логин, переменная с паролем, имя, фамилия, админ, сменить пароль при входе
    ('admin', 'DEV_ADMIN_PASSWORD', 'Администратор', 'Штаба', True, False),
    ('boec', 'DEV_BOEC_PASSWORD', 'Иван', 'Петров', False, True),
]


def read_env_file(path: Path) -> dict[str, str]:
    """Простейший разбор файла .env: строки вида KEY=value."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


class Command(BaseCommand):
    help = 'Создаёт тестовых пользователей (только при DEBUG=True)'

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('seed_dev доступен только в режиме разработки (DEBUG=True)')

        env_file = read_env_file(Path(settings.BASE_DIR) / '.env')
        for username, env_key, first, last, is_admin, must_change in DEV_USERS:
            password = os.environ.get(env_key) or env_file.get(env_key)
            generated = not password
            if generated:
                password = secrets.token_urlsafe(9)

            user, created = User.objects.get_or_create(username=username)
            user.first_name, user.last_name = first, last
            user.is_staff = user.is_superuser = is_admin
            user.must_change_password = must_change
            user.set_password(password)
            user.save()

            status = 'создан' if created else 'обновлён'
            if generated:
                self.stdout.write(f'{status}: {username}, пароль: {password} (сгенерирован)')
            else:
                self.stdout.write(f'{status}: {username}, пароль из {env_key}')
