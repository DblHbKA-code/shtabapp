from django.contrib import admin
from django.db.models import Count, Q
from django.utils import timezone
from django.utils.html import format_html

from .models import HQPosition, Membership, Squad


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    autocomplete_fields = ('user',)
    fields = ('user', 'position', 'is_active', 'left_at')


@admin.register(Squad)
class SquadAdmin(admin.ModelAdmin):
    list_display = ('emblem_preview', 'name', 'direction', 'members_count', 'commander', 'founded_year', 'is_active')
    list_display_links = ('emblem_preview', 'name')
    list_filter = ('direction', 'is_active')
    search_fields = ('name',)
    inlines = [MembershipInline]
    actions = ['disband', 'restore']
    readonly_fields = ('emblem_preview',)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            active_members=Count('memberships', filter=Q(memberships__is_active=True), distinct=True),
        ).prefetch_related('memberships__user')

    @admin.display(description='Эмблема')
    def emblem_preview(self, squad):
        if not squad.emblem:
            return '-'
        return format_html('<img src="{}" style="height:36px;width:36px;border-radius:50%;object-fit:cover">',
                           squad.emblem.url)

    @admin.display(description='Бойцов', ordering='active_members')
    def members_count(self, squad):
        return squad.active_members

    @admin.display(description='Командир')
    def commander(self, squad):
        for m in squad.memberships.all():  # уже подгружено, без запроса на строку
            if m.is_active and m.position == Membership.Position.COMMANDER:
                return m.user.full_name
        return '-'

    # Отряд не удаляют: вместе с ним пропали бы составы, участие и целина. Его расформировывают.
    def has_delete_permission(self, request, obj=None):
        return False

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop('delete_selected', None)
        return actions

    @admin.action(description='Расформировать (история сохраняется)')
    def disband(self, request, queryset):
        self.message_user(request, f'Расформировано: {queryset.update(is_active=False)}')

    @admin.action(description='Вернуть в действующие')
    def restore(self, request, queryset):
        self.message_user(request, f'Возвращено: {queryset.update(is_active=True)}')


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'squad', 'position', 'is_active', 'joined_at', 'left_at')
    list_filter = ('squad', 'position', 'is_active')
    list_select_related = ('user', 'squad')
    search_fields = ('user__last_name', 'user__first_name', 'user__username')
    autocomplete_fields = ('user', 'squad')
    date_hierarchy = 'joined_at'

    def save_model(self, request, obj, form, change):
        # снятое с отряда членство получает дату выхода, как при исключении в приложении
        if not obj.is_active and obj.left_at is None:
            obj.left_at = timezone.localdate()
        if obj.is_active:
            obj.left_at = None
        super().save_model(request, obj, form, change)


@admin.register(HQPosition)
class HQPositionAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'rso_direction', 'direction', 'started_at', 'is_active')
    list_filter = ('role', 'rso_direction', 'is_active')
    list_select_related = ('user',)
    search_fields = ('user__last_name', 'user__first_name', 'direction')
    autocomplete_fields = ('user',)
