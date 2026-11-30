"""Выдача аккаунтов: генерация логина и временного пароля."""

import re
import secrets

from .models import User

_TRANSLIT = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e', 'ж': 'zh',
    'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o',
    'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts',
    'ч': 'ch', 'ш': 'sh', 'щ': 'shch', 'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu',
    'я': 'ya',
}

# Без похожих символов (0/O, 1/l/I), чтобы временный пароль было легко продиктовать
_PASSWORD_ALPHABET = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'


def translit(text: str) -> str:
    result = ''.join(_TRANSLIT.get(ch, ch) for ch in text.lower())
    return re.sub(r'[^a-z0-9]', '', result)


def generate_username(last_name: str, first_name: str, middle_name: str = '') -> str:
    """petrov.iv для «Петров Иван Васильевич»; при совпадении добавляется номер."""
    base = translit(last_name) or 'user'
    initials = translit(first_name[:1]) + translit(middle_name[:1])
    if initials:
        base = f'{base}.{initials}'
    username, n = base, 2
    while User.objects.filter(username__iexact=username).exists():
        username, n = f'{base}{n}', n + 1
    return username


def generate_password(length: int = 10) -> str:
    while True:
        password = ''.join(secrets.choice(_PASSWORD_ALPHABET) for _ in range(length))
        # хотя бы одна цифра и одна буква, чтобы пройти валидаторы Django
        if any(c.isdigit() for c in password) and any(c.isalpha() for c in password):
            return password


def create_account(*, last_name: str, first_name: str, middle_name: str = '',
                   **profile) -> tuple[User, str]:
    """Создаёт аккаунт с временным паролем. Возвращает пользователя и пароль."""
    password = generate_password()
    user = User(
        username=generate_username(last_name, first_name, middle_name),
        last_name=last_name.strip(),
        first_name=first_name.strip(),
        middle_name=middle_name.strip(),
        must_change_password=True,
        **profile,
    )
    user.set_password(password)
    user.save()
    return user, password


def reset_password(user: User) -> str:
    password = generate_password()
    user.set_password(password)
    user.must_change_password = True
    user.save(update_fields=['password', 'must_change_password'])
    return password
