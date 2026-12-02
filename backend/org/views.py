from django.db import transaction
from django.db.models import Count, Prefetch, Q
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import SearchFilter
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from config.uploads import validated_image

from accounts.models import User
from accounts.services import create_account, reset_password

from .models import HQPosition, Membership, Squad
from .permissions import (
    IsHQLeadershipOrReadOnly, can_manage_squad, can_manage_user, commanded_squad_ids,
    is_hq_leadership, is_hq_staff,
)
from .serializers import (
    HQPositionSerializer, MemberDetailSerializer, MembershipUpdateSerializer,
    MemberSerializer, NewAccountSerializer, NewMemberSerializer, SquadSerializer,
    TransferSerializer, UserBriefSerializer, UserProfileUpdateSerializer,
)


def _check_position_allowed(user, position: str) -> None:
    if position in Membership.COMMAND_POSITIONS and not is_hq_leadership(user):
        raise PermissionDenied('Командный состав назначает только руководство Штаба.')


class SquadViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                   mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """Отряды. Удаления нет: расформированный отряд помечается is_active=False."""

    serializer_class = SquadSerializer
    permission_classes = [IsHQLeadershipOrReadOnly]
    filterset_fields = ('direction', 'is_active')

    def get_queryset(self):
        return Squad.objects.annotate(
            members_count=Count('memberships', filter=Q(memberships__is_active=True)),
        ).prefetch_related(Prefetch(
            'memberships',
            queryset=Membership.objects.filter(
                is_active=True, position=Membership.Position.COMMANDER,
            ).select_related('user'),
            to_attr='commanders',
        )).order_by('-is_active', 'name')

    def get_permissions(self):
        # Составом отряда управляет и командный состав, проверка внутри действий
        if self.action in ('members', 'emblem'):
            return []
        return super().get_permissions()

    @action(detail=True, methods=['post', 'delete'], parser_classes=[MultiPartParser])
    def emblem(self, request, pk=None):
        """Эмблема отряда (multipart, поле image): командный состав отряда или Штаб."""
        squad = self.get_object()
        if not can_manage_squad(request.user, squad):
            raise PermissionDenied('Эмблему меняет командный состав отряда или Штаб.')
        if request.method == 'DELETE':
            squad.emblem.delete(save=True)
        else:
            squad.emblem = validated_image(request)
            squad.save(update_fields=['emblem'])
        return Response(self.get_serializer(self.get_queryset().get(pk=squad.pk)).data)

    @action(detail=True, methods=['get', 'post'])
    def members(self, request, pk=None):
        if not request.user.is_authenticated:
            raise PermissionDenied()
        squad = self.get_object()
        manager = can_manage_squad(request.user, squad)

        if request.method == 'GET':
            qs = squad.memberships.filter(is_active=True).select_related('user')
            serializer_cls = MemberDetailSerializer if manager else MemberSerializer
            return Response(serializer_cls(qs, many=True).data)

        if not manager:
            raise PermissionDenied('Добавлять бойцов может командный состав отряда или Штаб.')
        serializer = NewMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        position = data.pop('position')
        _check_position_allowed(request.user, position)

        with transaction.atomic():
            user, password = create_account(**data)
            membership = Membership.objects.create(user=user, squad=squad, position=position)
        return Response({
            'member': MemberDetailSerializer(membership).data,
            'username': user.username,
            'password': password,
        }, status=status.HTTP_201_CREATED)


class MembershipViewSet(mixins.UpdateModelMixin, mixins.DestroyModelMixin,
                        viewsets.GenericViewSet):
    """Смена должности и исключение из отряда (запись сохраняется в истории)."""

    queryset = Membership.objects.filter(is_active=True).select_related('user', 'squad')
    serializer_class = MembershipUpdateSerializer

    def _check(self, membership):
        if not can_manage_squad(self.request.user, membership.squad_id):
            raise PermissionDenied('Нет прав на управление этим отрядом.')
        # Снять или изменить командира/комиссара может только Штаб
        if membership.is_command:
            _check_position_allowed(self.request.user, membership.position)

    def perform_update(self, serializer):
        self._check(serializer.instance)
        _check_position_allowed(self.request.user, serializer.validated_data.get('position', ''))
        serializer.save()

    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        return Response(MemberDetailSerializer(self.get_object()).data)

    def perform_destroy(self, membership):
        self._check(membership)
        if membership.user_id == self.request.user.pk:
            raise PermissionDenied('Нельзя исключить самого себя.')
        membership.is_active = False
        membership.left_at = timezone.localdate()
        membership.save(update_fields=['is_active', 'left_at'])


class HQPositionViewSet(viewsets.ModelViewSet):
    serializer_class = HQPositionSerializer
    permission_classes = [IsHQLeadershipOrReadOnly]

    def get_queryset(self):
        return HQPosition.objects.filter(is_active=True).select_related('user')

    def perform_destroy(self, position):
        position.is_active = False
        position.save(update_fields=['is_active'])


class UserViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, mixins.UpdateModelMixin,
                  viewsets.GenericViewSet):
    """Поиск пользователей, выдача аккаунтов, правка анкеты, перевод между отрядами, сброс паролей."""

    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    serializer_class = UserBriefSerializer
    filter_backends = [SearchFilter]
    search_fields = ('last_name', 'first_name', 'middle_name', 'username')

    def get_queryset(self):
        user = self.request.user
        qs = User.objects.filter(is_active=True).prefetch_related(
            Prefetch('memberships', queryset=Membership.objects.select_related('squad')),
        )
        if is_hq_staff(user):
            return qs
        squads = commanded_squad_ids(user)
        if squads:
            return qs.filter(memberships__is_active=True, memberships__squad_id__in=squads).distinct()
        return qs.none()

    def create(self, request, *args, **kwargs):
        """Аккаунт без отряда, например для специалиста Штаба."""
        if not is_hq_leadership(request.user):
            raise PermissionDenied('Аккаунты без отряда выдаёт руководство Штаба.')
        serializer = NewAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, password = create_account(**serializer.validated_data)
        return Response({
            'user': UserBriefSerializer(user).data,
            'username': user.username,
            'password': password,
        }, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        target = self.get_object()
        if not can_manage_user(request.user, target):
            raise PermissionDenied('Нет прав на правку этого профиля.')
        serializer = UserProfileUpdateSerializer(target, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserBriefSerializer(self.get_queryset().get(pk=target.pk)).data)

    @action(detail=True, methods=['post'])
    def transfer(self, request, pk=None):
        """Перевод в другой отряд (только руководство Штаба): прежнее членство закрывается датой."""
        if not is_hq_leadership(request.user):
            raise PermissionDenied('Переводит между отрядами руководство Штаба.')
        target = self.get_object()
        serializer = TransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        squad = serializer.validated_data['squad']
        position = serializer.validated_data['position']
        with transaction.atomic():
            current = Membership.objects.filter(user=target, is_active=True).first()
            if current and current.squad_id == squad.pk:
                current.position = position
                current.save(update_fields=['position'])
            else:
                if current:
                    current.is_active = False
                    current.left_at = timezone.localdate()
                    current.save(update_fields=['is_active', 'left_at'])
                Membership.objects.create(user=target, squad=squad, position=position)
        return Response(UserBriefSerializer(self.get_queryset().get(pk=target.pk)).data)

    @action(detail=True, methods=['post'], url_path='reset-password')
    def reset_password(self, request, pk=None):
        target = User.objects.filter(pk=pk, is_active=True).first()
        if target is None or not can_manage_user(request.user, target):
            raise PermissionDenied('Нет прав на сброс пароля этого пользователя.')
        return Response({'username': target.username, 'password': reset_password(target)})
