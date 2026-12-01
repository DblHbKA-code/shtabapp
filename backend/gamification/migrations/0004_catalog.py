"""Стартовый каталог персонализации и шевроны. Цены и состав Штаб меняет в админке."""

from django.db import migrations

# вид, название, значение, цена, доступно с баллов
CATALOG = [
    ('jacket_color', 'Целинка', '#c8935f', 0, 0),
    ('jacket_color', 'Песочная', '#d6b47c', 60, 0),
    ('jacket_color', 'Оливковая', '#7b7d4b', 80, 0),
    ('jacket_color', 'Стройотрядовская синяя', '#3d5a8a', 100, 150),
    ('jacket_color', 'Тёмно-зелёная', '#4d6a3c', 100, 150),
    ('wear', 'Новая', 'new', 0, 0),
    ('wear', 'Закатанные рукава', 'rolled', 60, 0),
    ('wear', 'Потёртая, «с целины»', 'worn', 80, 50),
    ('nick_color', 'Красное имя', '#e03131', 40, 0),
    ('nick_color', 'Синее имя', '#1c7ed6', 40, 0),
    ('nick_color', 'Зелёное имя', '#2f9e44', 40, 0),
    ('nick_color', 'Золотое имя', '#e8a400', 150, 300),
    ('prefix', 'Мастерок', '⚒', 30, 0),
    ('prefix', 'Звезда', '★', 50, 50),
    ('prefix', 'Огонёк', '🔥', 50, 50),
    ('suffix', '[ЛСО]', '[ЛСО]', 40, 0),
    ('suffix', '· целинник', '· целинник', 60, 50),
    ('suffix', '· ветеран', '· ветеран', 100, 600),
    ('title', 'Боец с огоньком', 'Боец с огоньком', 50, 0),
    ('title', 'Строитель зари', 'Строитель зари', 70, 50),
    ('title', 'Душа отряда', 'Душа отряда', 70, 50),
    ('title', 'Легенда Штаба', 'Легенда Штаба', 300, 1000),
    ('background', 'Обычный', 'plain', 0, 0),
    ('background', 'Тайга', 'taiga', 80, 0),
    ('background', 'Стройка', 'construction', 80, 0),
    ('background', 'Кубанское поле', 'field', 80, 0),
    ('background', 'Ночной костёр', 'campfire', 120, 150),
    ('frame', 'Без рамки', 'none', 0, 0),
    ('frame', 'Бронзовая', 'bronze', 60, 50),
    ('frame', 'Серебряная', 'silver', 120, 300),
    ('frame', 'Золотая', 'gold', 200, 600),
    ('badge_slots', '+3 места для значков', '3', 100, 0),
    ('badge_slots', '+4 места для значков', '4', 200, 150),
]

CHEVRONS = [
    ('rso', 'РСО'),
    ('region', 'Кубань'),
    ('hq', 'Штаб СО КубГАУ'),
]


def create(apps, schema_editor):
    Cosmetic = apps.get_model('gamification', 'Cosmetic')
    Chevron = apps.get_model('gamification', 'Chevron')
    for order, (kind, name, value, price, min_points) in enumerate(CATALOG, start=1):
        Cosmetic.objects.get_or_create(kind=kind, value=value, defaults=dict(
            name=name, price=price, min_level_points=min_points, order=order,
        ))
    for key, title in CHEVRONS:
        Chevron.objects.get_or_create(key=key, defaults={'title': title})


def remove(apps, schema_editor):
    apps.get_model('gamification', 'Cosmetic').objects.filter(owners__isnull=True).delete()
    apps.get_model('gamification', 'Chevron').objects.filter(image='').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('gamification', '0003_personalization_insignia'),
    ]

    operations = [
        migrations.RunPython(create, remove),
    ]
