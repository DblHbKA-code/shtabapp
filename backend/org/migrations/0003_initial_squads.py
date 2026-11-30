"""Отряды Штаба СО КубГАУ на момент запуска системы."""

from django.db import migrations

SQUADS = [
    ('Викинг', 'ssho'),
    ('Серафим', 'ssho'),
    ('Дионис', 'ssho'),
    ('Кракен', 'sputo'),
    ('Пегас', 'sservo'),
    ('Калипсо', 'spo'),
    ('Коалиция', 'sso'),
    ('Энергия Кубани', 'seo'),
    ('Искра 2.0 им. А.В. Винникова', 'seo'),
]


def create_squads(apps, schema_editor):
    Squad = apps.get_model('org', 'Squad')
    for name, direction in SQUADS:
        Squad.objects.get_or_create(name=name, defaults={'direction': direction})


def remove_squads(apps, schema_editor):
    # Откат удаляет только пустые отряды из этого списка, чтобы не потерять составы
    Squad = apps.get_model('org', 'Squad')
    Squad.objects.filter(
        name__in=[name for name, _ in SQUADS], memberships__isnull=True,
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('org', '0002_squad_directions'),
    ]

    operations = [
        migrations.RunPython(create_squads, remove_squads),
    ]
