from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Пользователь системы. Аккаунты выдаёт Штаб или командный состав отряда."""

    middle_name = models.CharField('отчество', max_length=150, blank=True)
    phone = models.CharField('телефон', max_length=32, blank=True)
    birth_date = models.DateField('дата рождения', null=True, blank=True)
    faculty = models.CharField('факультет', max_length=200, blank=True)
    course = models.PositiveSmallIntegerField('курс', null=True, blank=True)
    study_group = models.CharField('учебная группа', max_length=50, blank=True)
    photo = models.ImageField('фото', upload_to='users/', null=True, blank=True)
    must_change_password = models.BooleanField(
        'сменить пароль при входе',
        default=True,
        help_text='Включено для выданных аккаунтов с временным паролем.',
    )

    class Meta:
        verbose_name = 'пользователь'
        verbose_name_plural = 'пользователи'
        ordering = ['last_name', 'first_name']

    @property
    def full_name(self) -> str:
        parts = [self.last_name, self.first_name, self.middle_name]
        return ' '.join(p for p in parts if p) or self.username

    def __str__(self) -> str:
        return self.full_name
