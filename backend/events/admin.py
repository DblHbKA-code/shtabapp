from django.contrib import admin
from django.db.models import Count, Q
from django.utils import timezone
from django.utils.html import format_html

from notifications import events as notify

from .models import Event, EventTask, Participation, Sphere


@admin.register(Sphere)
class SphereAdmin(admin.ModelAdmin):
    list_display = ('name', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('name',)

    # Сферу не удаляют: на неё ссылаются мероприятия. Её выключают, и она пропадает из форм.
    def has_delete_permission(self, request, obj=None):
        return not (obj and obj.event_set.exists())


class ParticipationInline(admin.TabularInline):
    model = Participation
    extra = 0
    autocomplete_fields = ('user',)
    fields = ('user', 'squad', 'role', 'attended')


class EventTaskInline(admin.TabularInline):
    model = EventTask
    extra = 0
    autocomplete_fields = ('assignee',)
    fields = ('title', 'assignee', 'due_date', 'status')


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'starts_at', 'sphere', 'organizer', 'status', 'participants', 'attended', 'report_state')
    list_filter = ('status', 'sphere', 'organizer_squad', 'starts_at')
    list_select_related = ('sphere', 'organizer_squad', 'report')
    search_fields = ('title', 'location')
    date_hierarchy = 'starts_at'
    autocomplete_fields = ('created_by', 'reviewed_by')
    readonly_fields = ('badge_preview', 'created_at', 'updated_at')
    inlines = [ParticipationInline, EventTaskInline]
    actions = ['approve', 'cancel']
    fieldsets = (
        (None, {'fields': ('title', 'description', 'sphere', 'location', ('starts_at', 'ends_at'))}),
        ('Организатор и статус', {'fields': ('organizer_squad', 'created_by', 'status', 'review_comment',
                                             'reviewed_by', 'reviewed_at')}),
        ('Запись', {'fields': ('registration_mode', 'capacity', 'open_to_all_squads')}),
        ('Баллы и значок', {'fields': ('points_participant', 'points_organizer', 'points_winner',
                                       'badge', 'badge_preview')}),
        ('Служебное', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            n_participants=Count('participations', distinct=True),
            n_attended=Count('participations', filter=Q(participations__attended=True), distinct=True),
        )

    @admin.display(description='Организатор', ordering='organizer_squad__name')
    def organizer(self, event):
        return event.organizer_squad.name if event.organizer_squad_id else 'Штаб'

    @admin.display(description='Записано', ordering='n_participants')
    def participants(self, event):
        return event.n_participants

    @admin.display(description='Были', ordering='n_attended')
    def attended(self, event):
        return event.n_attended

    @admin.display(description='Отчёт')
    def report_state(self, event):
        report = getattr(event, 'report', None)
        return report.get_status_display() if report else '-'

    @admin.display(description='Значок')
    def badge_preview(self, event):
        if not event.badge:
            return 'нет (рисуется автозначок)'
        return format_html('<img src="{}" style="height:64px;width:64px;border-radius:50%;object-fit:cover">',
                           event.badge.url)

    # Опубликованное мероприятие удалять нельзя: пропадут участие, баллы и значки. Его отменяют.
    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.status in (Event.Status.PUBLISHED, Event.Status.CANCELLED):
            return False
        return super().has_delete_permission(request, obj)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop('delete_selected', None)
        return actions

    # Действия делают то же, что кнопки в приложении, включая уведомления бойцам.

    @admin.action(description='Согласовать выбранные (опубликовать)')
    def approve(self, request, queryset):
        count = 0
        for event in queryset.filter(status=Event.Status.PENDING).select_related('organizer_squad'):
            event.status = Event.Status.PUBLISHED
            event.reviewed_by, event.reviewed_at, event.review_comment = request.user, timezone.now(), ''
            event.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'review_comment', 'updated_at'])
            notify.event_published(event, request.user)
            count += 1
        self.message_user(request, f'Согласовано: {count} (согласуются только мероприятия «На согласовании»)')

    @admin.action(description='Отменить выбранные')
    def cancel(self, request, queryset):
        count = 0
        for event in queryset.exclude(status=Event.Status.CANCELLED):
            was_published = event.status == Event.Status.PUBLISHED
            event.status = Event.Status.CANCELLED
            event.save(update_fields=['status', 'updated_at'])
            if was_published:
                notify.event_cancelled(event, request.user)
            count += 1
        self.message_user(request, f'Отменено: {count}')
