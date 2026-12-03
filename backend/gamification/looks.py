"""Персонализация за баллы: каталог, покупка, надевание, значки на куртке."""

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from accounts.models import User

from . import scoring
from .models import Cosmetic, OwnedCosmetic, UserLook

K = Cosmetic.Kind

# что надето по умолчанию, пока боец ничего не выбрал
DEFAULT_LOOK = {
    K.JACKET_COLOR: '#c8935f',  # целинка, как на рис. 1 Положения
    K.WEAR: 'new',
    K.NICK_COLOR: None,
    K.PREFIX: None,
    K.SUFFIX: None,
    K.TITLE: None,
    K.BACKGROUND: 'plain',
    K.FRAME: 'none',
}
BASE_BADGE_SLOTS = 6


def is_admin(user_id) -> bool:
    return User.objects.filter(pk=user_id, is_superuser=True).exists()


def owned_ids(user_id) -> set[int]:
    """Купленное плюс всё бесплатное; у админа - ещё и все пасхалки."""
    bought = set(OwnedCosmetic.objects.filter(user_id=user_id).values_list('cosmetic_id', flat=True))
    free = Cosmetic.objects.filter(price=0)
    if not is_admin(user_id):
        free = free.filter(admin_only=False)
    admin = Cosmetic.objects.filter(admin_only=True) if is_admin(user_id) else Cosmetic.objects.none()
    return bought | set(free.values_list('id', flat=True)) | set(admin.values_list('id', flat=True))


def badge_slots(user_id) -> int:
    extra = sum(
        int(v) for v in Cosmetic.objects.filter(kind=K.BADGE_SLOTS, owners__user_id=user_id)
        .values_list('value', flat=True) if str(v).isdigit()
    )
    return BASE_BADGE_SLOTS + extra


def looks_for(user_ids) -> dict[int, dict]:
    """Надетое оформление для нескольких бойцов (для профиля и рейтинга)."""
    result = {uid: dict(DEFAULT_LOOK) for uid in user_ids}
    for look in UserLook.objects.filter(user_id__in=user_ids).prefetch_related('equipped'):
        for item in look.equipped.all():
            result[look.user_id][item.kind] = item.value
    return result


def worn_badges(user_id, earned_event_ids: list[int]) -> list[int]:
    """Значки на куртке: выбранные бойцом, иначе последние полученные."""
    slots = badge_slots(user_id)
    look = UserLook.objects.filter(user_id=user_id).first()
    chosen = [e for e in (look.worn_badges if look else []) if e in earned_event_ids]
    return (chosen or earned_event_ids[::-1])[:slots]


def _catalog(user):
    owned = owned_ids(user.pk)
    look = UserLook.objects.filter(user=user).prefetch_related('equipped').first()
    equipped = {c.id for c in look.equipped.all()} if look else set()
    earned = scoring.earned(scoring.user_stats([user.pk])[user.pk])
    return [
        {
            'id': c.id, 'kind': c.kind, 'kind_display': c.get_kind_display(), 'name': c.name,
            'value': c.value, 'price': c.price, 'min_level_points': c.min_level_points,
            'admin_only': c.admin_only,
            'owned': c.id in owned, 'equipped': c.id in equipped,
            'available': user.is_superuser if c.admin_only else earned >= c.min_level_points,
        }
        for c in Cosmetic.objects.filter(is_active=True)
    ]


def _state(user):
    earned_ids = list(scoring.earning_participations().filter(user=user)
                      .order_by('event__starts_at').values_list('event_id', flat=True))
    return {
        'balance': scoring.balance(user.pk),
        'catalog': _catalog(user),
        'look': looks_for([user.pk])[user.pk],
        'badge_slots': badge_slots(user.pk),
        'worn_badge_ids': worn_badges(user.pk, earned_ids),
    }


@api_view(['GET'])
def personalization(request):
    return Response(_state(request.user))


@api_view(['POST'])
def buy(request, cosmetic_id):
    with transaction.atomic():
        # блокируем бойца: две быстрые покупки не потратят баллы дважды
        User.objects.select_for_update().get(pk=request.user.pk)
        item = get_object_or_404(Cosmetic, pk=cosmetic_id, is_active=True)
        if item.admin_only and not request.user.is_superuser:
            raise PermissionDenied('Это пасхалка: её нельзя купить, только получить от администратора.')
        if item.id in owned_ids(request.user.pk):
            raise ValidationError('Уже есть.')
        if scoring.earned(scoring.user_stats([request.user.pk])[request.user.pk]) < item.min_level_points:
            raise PermissionDenied(f'Откроется с {item.min_level_points} баллов.')
        if scoring.balance(request.user.pk) < item.price:
            raise ValidationError('Не хватает баллов.')
        OwnedCosmetic.objects.create(user=request.user, cosmetic=item, price=item.price)
        if item.kind in Cosmetic.EQUIPPABLE:
            _equip(request.user, item)
    return Response(_state(request.user), status=status.HTTP_201_CREATED)


def _equip(user, item):
    look, _ = UserLook.objects.get_or_create(user=user)
    look.equipped.remove(*look.equipped.filter(kind=item.kind))
    look.equipped.add(item)


@api_view(['POST'])
def equip(request, cosmetic_id):
    item = get_object_or_404(Cosmetic, pk=cosmetic_id, is_active=True)
    if item.kind not in Cosmetic.EQUIPPABLE:
        raise ValidationError('Это нельзя надеть.')
    if item.id not in owned_ids(request.user.pk):
        raise PermissionDenied('Сначала получите этот элемент.')
    _equip(request.user, item)
    return Response(_state(request.user))


@api_view(['POST'])
def unequip(request, kind):
    if kind not in Cosmetic.EQUIPPABLE:
        raise ValidationError('Неизвестный вид оформления.')
    look = UserLook.objects.filter(user=request.user).first()
    if look:
        look.equipped.remove(*look.equipped.filter(kind=kind))
    return Response(_state(request.user))


@api_view(['POST'])
def set_worn_badges(request):
    """Раскладка: какие значки мероприятий «носить» на куртке, в каком порядке."""
    ids = request.data.get('event_ids')
    if not isinstance(ids, list) or not all(isinstance(i, int) for i in ids):
        raise ValidationError({'event_ids': 'Нужен список id мероприятий.'})
    earned = set(scoring.earning_participations().filter(user=request.user).values_list('event_id', flat=True))
    if not set(ids) <= earned:
        raise ValidationError({'event_ids': 'Можно носить только полученные значки.'})
    slots = badge_slots(request.user.pk)
    if len(ids) > slots:
        raise ValidationError({'event_ids': f'На куртке мест: {slots}.'})
    look, _ = UserLook.objects.get_or_create(user=request.user)
    look.worn_badges = list(dict.fromkeys(ids))
    look.save(update_fields=['worn_badges'])
    return Response(_state(request.user))
