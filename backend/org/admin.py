from django.contrib import admin

from .models import HQPosition, Membership, Squad


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    autocomplete_fields = ('user',)
    fields = ('user', 'position', 'is_active', 'left_at')


@admin.register(Squad)
class SquadAdmin(admin.ModelAdmin):
    list_display = ('name', 'direction', 'founded_year', 'is_active')
    list_filter = ('direction', 'is_active')
    search_fields = ('name',)
    inlines = [MembershipInline]


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'squad', 'position', 'is_active', 'joined_at')
    list_filter = ('squad', 'position', 'is_active')
    search_fields = ('user__last_name', 'user__first_name', 'user__username')
    autocomplete_fields = ('user', 'squad')


@admin.register(HQPosition)
class HQPositionAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'direction', 'is_active')
    list_filter = ('role', 'is_active')
    search_fields = ('user__last_name', 'user__first_name', 'direction')
    autocomplete_fields = ('user',)
