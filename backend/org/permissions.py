"""Кто что может в структуре Штаба.

Правила:
- руководство Штаба (и суперпользователь) управляет всем: отряды, должности, аккаунты;
- командный состав отряда управляет своим отрядом: добавляет и исключает бойцов
  и кандидатов, сбрасывает им пароли; назначать командный состав может только
  руководство Штаба;
- остальные видят список отрядов и составы без личных данных.
"""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import HQPosition, Membership, Squad


def is_hq_leadership(user) -> bool:
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user.hq_positions.filter(
        is_active=True, role__in=HQPosition.LEADERSHIP_ROLES,
    ).exists()


def is_hq_staff(user) -> bool:
    if not user.is_authenticated:
        return False
    return user.is_superuser or user.hq_positions.filter(is_active=True).exists()


def commanded_squad_ids(user) -> set[int]:
    if not user.is_authenticated:
        return set()
    return set(
        user.memberships.filter(
            is_active=True, position__in=Membership.COMMAND_POSITIONS,
        ).values_list('squad_id', flat=True)
    )


def can_manage_squad(user, squad: Squad | int) -> bool:
    squad_id = squad if isinstance(squad, int) else squad.pk
    return is_hq_leadership(user) or squad_id in commanded_squad_ids(user)


def can_manage_user(manager, target) -> bool:
    """Может ли manager сбрасывать пароль и редактировать аккаунт target."""
    if manager.pk == target.pk:
        return False  # свой пароль меняют через смену пароля
    if is_hq_leadership(manager):
        return True
    if target.is_superuser or is_hq_staff(target):
        return False
    target_squads = set(
        target.memberships.filter(is_active=True).values_list('squad_id', flat=True)
    )
    return bool(target_squads & commanded_squad_ids(manager))


class IsHQLeadershipOrReadOnly(BasePermission):
    message = 'Доступно только руководству Штаба.'

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return request.user.is_authenticated
        return is_hq_leadership(request.user)
