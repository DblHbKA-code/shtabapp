"""Стартовые уровни и достижения. Названия и пороги Штаб меняет в админке."""

from django.db import migrations

LEVELS = [
    ('Новичок', 0), ('Боец', 50), ('Активист', 150), ('Опытный', 300),
    ('Ветеран', 600), ('Легенда', 1000),
]

ACHIEVEMENTS = [
    # название, описание, значок, условие, порог, бонус
    ('Первый шаг', 'Посетить первое мероприятие', '👣', 'attended', 1, 5),
    ('В движении', 'Посетить 10 мероприятий', '🚀', 'attended', 10, 20),
    ('Неутомимый', 'Посетить 25 мероприятий', '🔥', 'attended', 25, 50),
    ('Разносторонний', 'Побывать на мероприятиях 4 разных сфер', '🧭', 'spheres', 4, 20),
    ('Мастер на все руки', 'Побывать на мероприятиях всех 8 сфер', '🌈', 'spheres', 8, 50),
    ('Организатор', 'Организовать мероприятие', '🛠', 'organized', 1, 10),
    ('Мотор отряда', 'Организовать 5 мероприятий', '⚙️', 'organized', 5, 30),
    ('Победитель', 'Победить или стать призёром', '🏆', 'won', 1, 10),
    ('Сотня', 'Набрать 100 баллов за мероприятия', '💯', 'points', 100, 10),
]


def create(apps, schema_editor):
    Level = apps.get_model('gamification', 'Level')
    Achievement = apps.get_model('gamification', 'Achievement')
    for name, points in LEVELS:
        Level.objects.get_or_create(name=name, defaults={'min_points': points})
    for order, (title, description, icon, rule, threshold, bonus) in enumerate(ACHIEVEMENTS, start=1):
        Achievement.objects.get_or_create(title=title, defaults=dict(
            description=description, icon=icon, rule=rule, threshold=threshold,
            bonus_points=bonus, order=order * 10,
        ))


def remove(apps, schema_editor):
    apps.get_model('gamification', 'Level').objects.filter(name__in=[n for n, _ in LEVELS]).delete()
    apps.get_model('gamification', 'Achievement').objects.filter(
        title__in=[a[0] for a in ACHIEVEMENTS]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('gamification', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create, remove),
    ]
