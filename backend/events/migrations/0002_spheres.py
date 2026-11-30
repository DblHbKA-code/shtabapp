"""Стартовый справочник сфер мероприятий. Штаб дополняет его в админке."""

from django.db import migrations

SPHERES = [
    'Добровольческое', 'Досуговое', 'Спортивное', 'Творческое', 'Патриотическое',
    'Профориентационное', 'Медиа', 'Трудовое',
]


def create_spheres(apps, schema_editor):
    Sphere = apps.get_model('events', 'Sphere')
    for order, name in enumerate(SPHERES, start=1):
        Sphere.objects.get_or_create(name=name, defaults={'order': order * 10})


def remove_spheres(apps, schema_editor):
    Sphere = apps.get_model('events', 'Sphere')
    Sphere.objects.filter(name__in=SPHERES, event__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('events', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_spheres, remove_spheres),
    ]
