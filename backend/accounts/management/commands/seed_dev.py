"""Тестовые пользователи и демо-данные для локальной разработки. Не запускать на продакшене.

Пароли не хранятся в коде. Их можно задать переменными окружения
DEV_ADMIN_PASSWORD и DEV_BOEC_PASSWORD (например, в backend/.env);
если переменная не задана, пароль генерируется и печатается в консоль.

С флагом --demo дополнительно создаются (повторный запуск ничего не дублирует):
- admin - командир Штаба, boec - командир отряда «Викинг» (без обязательной смены пароля);
- два бойца «Викинга» без пароля для входа (только для списков);
- мероприятия: идущее сейчас с записанными бойцами, предстоящее Штаба,
  отрядное на согласовании.
"""

import os
import secrets
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import User

DEV_USERS = [
    # логин, переменная с паролем, имя, фамилия, админ, сменить пароль при входе
    ('admin', 'DEV_ADMIN_PASSWORD', 'Администратор', 'Штаба', True, False),
    ('boec', 'DEV_BOEC_PASSWORD', 'Иван', 'Петров', False, True),
]

DEMO_FIGHTERS = [('demo.f1', 'Соколов', 'Артём'), ('demo.f2', 'Орлова', 'Дарья')]


def read_env_file(path: Path) -> dict[str, str]:
    """Простейший разбор файла .env: строки вида KEY=value."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


class Command(BaseCommand):
    help = 'Создаёт тестовых пользователей (только при DEBUG=True); --demo добавляет демо-данные'

    def add_arguments(self, parser):
        parser.add_argument('--demo', action='store_true', help='создать демо-отряд и мероприятия')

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
            user.must_change_password = must_change and not options['demo']
            user.set_password(password)
            user.save()

            status = 'создан' if created else 'обновлён'
            if generated:
                self.stdout.write(f'{status}: {username}, пароль: {password} (сгенерирован)')
            else:
                self.stdout.write(f'{status}: {username}, пароль из {env_key}')

        if options['demo']:
            self.create_demo()

    def create_demo(self):
        from events.models import Event, Participation, Sphere
        from org.models import HQPosition, Membership, Squad

        admin = User.objects.get(username='admin')
        boec = User.objects.get(username='boec')
        viking = Squad.objects.get(name='Викинг')

        HQPosition.objects.get_or_create(user=admin, role=HQPosition.Role.COMMANDER, is_active=True)
        if not Membership.objects.filter(user=boec, is_active=True).exists():
            Membership.objects.create(user=boec, squad=viking, position=Membership.Position.COMMANDER)

        fighters = []
        for username, last, first in DEMO_FIGHTERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={'last_name': last, 'first_name': first, 'must_change_password': False},
            )
            if created:
                user.set_unusable_password()
                user.save(update_fields=['password'])
            if not Membership.objects.filter(user=user, is_active=True).exists():
                Membership.objects.create(user=user, squad=viking)
            fighters.append(user)

        now = timezone.now()

        def event(title, sphere, start, hours, **kw):
            defaults = {
                'sphere': Sphere.objects.get(name=sphere), 'location': 'КубГАУ',
                'starts_at': start, 'ends_at': start + timedelta(hours=hours),
                'created_by': admin, 'status': Event.Status.PUBLISHED,
            }
            defaults.update(kw)
            obj, _ = Event.objects.get_or_create(title=title, defaults=defaults)
            return obj

        ongoing = event('Субботник на кампусе', 'Добровольческое', now - timedelta(hours=1), 4,
                        location='Кампус КубГАУ')
        for user in fighters:
            Participation.objects.get_or_create(event=ongoing, user=user, defaults={'squad': viking})
        event('Турнир по волейболу', 'Спортивное', now + timedelta(days=10), 3,
              location='Спорткомплекс КубГАУ', capacity=20)
        event('Отрядный квиз', 'Досуговое', now + timedelta(days=12), 2, location='Ауд. 101',
              organizer_squad=viking, created_by=boec, status=Event.Status.PENDING)

        from gamification.models import LaborSemester
        semester, _ = LaborSemester.objects.get_or_create(
            squad=viking, year=now.year if now.month >= 9 else now.year - 1,
            defaults={'location': 'Краснодарский край, ст. Динская', 'employer': 'АО «Кубань-Агро»',
                      'created_by': admin},
        )
        semester.participants.add(boec, *fighters)

        self.stdout.write('демо-данные: admin - командир Штаба, boec - командир «Викинга», '
                          '2 бойца, 3 мероприятия, целина «Викинга»')
