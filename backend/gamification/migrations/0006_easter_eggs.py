"""Пасхальные элементы оформления: видны всем в каталоге, носит только администратор."""

from django.db import migrations

EGGS = [
    # вид, название, значение
    ('jacket_color', 'Чёрная парадная', '#1b1b1f'),
    ('nick_color', 'Радужное имя', 'rainbow'),
    ('prefix', 'Корона', '👑'),
    ('title', 'Создатель системы', 'Создатель системы'),
    ('background', 'Матрица', 'matrix'),
    ('frame', 'Админская', 'admin'),
]


def create(apps, schema_editor):
    Cosmetic = apps.get_model('gamification', 'Cosmetic')
    for order, (kind, name, value) in enumerate(EGGS, start=900):
        Cosmetic.objects.get_or_create(kind=kind, value=value, defaults=dict(
            name=name, price=0, admin_only=True, order=order,
        ))


def remove(apps, schema_editor):
    apps.get_model('gamification', 'Cosmetic').objects.filter(admin_only=True, owners__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('gamification', '0005_cosmetic_admin_only'),
    ]

    operations = [
        migrations.RunPython(create, remove),
    ]
