from django.contrib import admin
from django.utils.html import format_html, format_html_join

from .models import Report
from .serializers import report_state


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('event', 'event_date', 'status', 'overdue', 'external_participants', 'submitted_at', 'reviewed_by')
    list_filter = ('status', 'event__sphere', 'event__organizer_squad')
    list_select_related = ('event', 'reviewed_by')
    search_fields = ('event__title',)
    date_hierarchy = 'submitted_at'
    raw_id_fields = ('event', 'reviewed_by', 'submitted_by')
    readonly_fields = ('participants_list', 'links_list', 'created_at', 'updated_at')
    fieldsets = (
        (None, {'fields': ('event', 'status', 'description', 'external_participants', 'links', 'links_list')}),
        ('Проверка', {'fields': ('review_comment', 'reviewed_by', 'reviewed_at', 'submitted_by', 'submitted_at')}),
        ('Участники (по отметкам присутствия)', {'fields': ('participants_list',)}),
        ('Служебное', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    @admin.display(description='Дата мероприятия', ordering='event__starts_at')
    def event_date(self, report):
        return report.event.starts_at.date()

    @admin.display(description='Просрочен', boolean=True)
    def overdue(self, report):
        return report_state(report.event)[1]

    @admin.display(description='Ссылки на посты')
    def links_list(self, report):
        if not report.links:
            return '-'
        return format_html_join('', '<div><a href="{0}" target="_blank" rel="noreferrer">{0}</a></div>',
                                ((link,) for link in report.links))

    @admin.display(description='Были на мероприятии')
    def participants_list(self, report):
        people = report.event.participations.filter(attended=True).select_related('user', 'squad')
        rows = [(p.user.full_name, p.squad.name if p.squad else '-', p.get_role_display()) for p in people]
        if not rows:
            return 'Никто не отмечен'
        return format_html('<b>Всего: {}</b>{}', len(rows), format_html_join(
            '', '<div>{} · {} · {}</div>', rows))
