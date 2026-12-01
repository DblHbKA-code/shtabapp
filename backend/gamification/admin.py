from django.contrib import admin

from .models import (
    Achievement, Chevron, Cosmetic, ExPatch, LaborSemester, Level, OwnedCosmetic, PointsAdjustment,
)


@admin.register(Level)
class LevelAdmin(admin.ModelAdmin):
    list_display = ('name', 'min_points')


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ('icon', 'title', 'rule', 'threshold', 'bonus_points', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    list_display_links = ('title',)


@admin.register(PointsAdjustment)
class PointsAdjustmentAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'squad', 'amount', 'comment', 'created_by')
    autocomplete_fields = ('user',)
    readonly_fields = ('created_by',)

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Cosmetic)
class CosmeticAdmin(admin.ModelAdmin):
    list_display = ('name', 'kind', 'value', 'price', 'min_level_points', 'admin_only', 'order', 'is_active')
    list_filter = ('kind', 'admin_only', 'is_active')
    list_editable = ('price', 'min_level_points', 'admin_only', 'order', 'is_active')


@admin.register(OwnedCosmetic)
class OwnedCosmeticAdmin(admin.ModelAdmin):
    list_display = ('purchased_at', 'user', 'cosmetic', 'price')
    list_filter = ('cosmetic__kind',)
    readonly_fields = ('user', 'cosmetic', 'price', 'purchased_at')


@admin.register(Chevron)
class ChevronAdmin(admin.ModelAdmin):
    list_display = ('key', 'title', 'image')


@admin.register(LaborSemester)
class LaborSemesterAdmin(admin.ModelAdmin):
    list_display = ('squad', 'year', 'location', 'employer')
    list_filter = ('year', 'squad')
    filter_horizontal = ('participants',)


@admin.register(ExPatch)
class ExPatchAdmin(admin.ModelAdmin):
    list_display = ('user', 'kind', 'level', 'year_from', 'year_to', 'awarded_by')
    list_filter = ('kind', 'level')
    autocomplete_fields = ('user',)
