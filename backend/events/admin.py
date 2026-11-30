from django.contrib import admin

from .models import Event, EventTask, Participation, Sphere


@admin.register(Sphere)
class SphereAdmin(admin.ModelAdmin):
    list_display = ('name', 'order', 'is_active')
    list_editable = ('order', 'is_active')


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
    list_display = ('title', 'starts_at', 'sphere', 'organizer_squad', 'status')
    list_filter = ('status', 'sphere', 'organizer_squad')
    search_fields = ('title', 'location')
    date_hierarchy = 'starts_at'
    autocomplete_fields = ('created_by', 'reviewed_by')
    inlines = [ParticipationInline, EventTaskInline]
