from django.contrib import admin

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('event', 'status', 'submitted_at', 'reviewed_by')
    list_filter = ('status',)
    search_fields = ('event__title',)
    raw_id_fields = ('event',)
    readonly_fields = ('created_at', 'updated_at')
