from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from django.db.models import Prefetch
from django.utils import timezone

from org.models import HQPosition, Membership, Squad

from .models import User
from .services import reset_password

# Права в системе задаются должностями (отряд и Штаб), стандартные группы Django не используются
admin.site.unregister(Group)


class SquadFilter(admin.SimpleListFilter):
    title = 'отряд'
    parameter_name = 'squad'

    def lookups(self, request, model_admin):
        return list(Squad.objects.filter(is_active=True).values_list('id', 'name'))

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(memberships__squad_id=self.value(), memberships__is_active=True).distinct()
        return queryset


class HQStaffFilter(admin.SimpleListFilter):
    title = 'должность в Штабе'
    parameter_name = 'hq'

    def lookups(self, request, model_admin):
        return [('any', 'Есть должность'), *HQPosition.Role.choices]

    def queryset(self, request, queryset):
        value = self.value()
        if not value:
            return queryset
        positions = HQPosition.objects.filter(is_active=True)
        if value != 'any':
            positions = positions.filter(role=value)
        return queryset.filter(pk__in=positions.values('user_id'))


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    fields = ('squad', 'position', 'is_active', 'left_at')
    autocomplete_fields = ('squad',)


class HQPositionInline(admin.TabularInline):
    model = HQPosition
    extra = 0
    fields = ('role', 'rso_direction', 'direction', 'is_active')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'full_name', 'squad', 'hq_roles', 'study_group', 'is_active',
                    'must_change_password', 'last_login')
    list_filter = (SquadFilter, HQStaffFilter, 'is_active', 'is_superuser', 'must_change_password')
    search_fields = ('username', 'last_name', 'first_name', 'middle_name', 'phone', 'study_group')
    ordering = ('last_name', 'first_name')
    inlines = [MembershipInline, HQPositionInline]
    actions = ['reset_passwords', 'deactivate', 'activate']
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Профиль', {
            'fields': ('middle_name', 'phone', 'birth_date', 'faculty', 'course', 'study_group', 'photo',
                       'must_change_password'),
        }),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('ФИО', {'fields': ('last_name', 'first_name', 'middle_name')}),
    )

    def get_queryset(self, request):
        # отряд и должности для списка берём двумя запросами на всю страницу, а не по запросу на строку
        return super().get_queryset(request).prefetch_related(
            Prefetch('memberships', queryset=Membership.objects.filter(is_active=True).select_related('squad'),
                     to_attr='active_memberships'),
            Prefetch('hq_positions', queryset=HQPosition.objects.filter(is_active=True), to_attr='active_hq'),
        )

    @admin.display(description='ФИО', ordering='last_name')
    def full_name(self, user):
        return user.full_name

    @admin.display(description='Отряд')
    def squad(self, user):
        m = next(iter(user.active_memberships), None)
        return f'{m.squad.name} ({m.get_position_display()})' if m else '-'

    @admin.display(description='Штаб')
    def hq_roles(self, user):
        return ', '.join(p.get_role_display() for p in user.active_hq) or '-'

    # --- удаление: только пользователей без истории, остальных деактивируют ---

    def has_delete_permission(self, request, obj=None):
        if obj is not None and (
            obj.participations.exists() or obj.memberships.exists() or obj.created_events.exists()
            or obj.points_adjustments.exists()
        ):
            return False
        return super().has_delete_permission(request, obj)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop('delete_selected', None)  # массовое удаление затёрло бы историю участия
        return actions

    # --- действия ---

    @admin.action(description='Сбросить пароль и показать временный')
    def reset_passwords(self, request, queryset):
        users = list(queryset[:20])
        for user in users:
            password = reset_password(user)
            self.message_user(request, f'{user.username}: временный пароль {password} (покажется один раз)',
                              messages.WARNING)
        if queryset.count() > len(users):
            self.message_user(request, 'За раз сбрасывается не больше 20 паролей.', messages.ERROR)

    @admin.action(description='Деактивировать (вход закрыт, история сохраняется)')
    def deactivate(self, request, queryset):
        # себя не блокируем: иначе можно остаться без единого администратора
        count = queryset.exclude(pk=request.user.pk).update(is_active=False)
        self.message_user(request, f'Деактивировано: {count}')

    @admin.action(description='Активировать')
    def activate(self, request, queryset):
        self.message_user(request, f'Активировано: {queryset.update(is_active=True)}')

    def save_formset(self, request, form, formset, change):
        # членство, снятое в админке, получает дату выхода, как и при исключении в приложении
        instances = formset.save(commit=False)
        for obj in instances:
            if isinstance(obj, Membership) and not obj.is_active and obj.left_at is None:
                obj.left_at = timezone.localdate()
            obj.save()
        formset.save_m2m()
        for obj in formset.deleted_objects:
            obj.delete()
