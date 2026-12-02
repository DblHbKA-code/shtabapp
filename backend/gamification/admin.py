from django.contrib import admin
from django.utils.html import format_html

from .models import (
    Achievement, Chevron, Cosmetic, ExPatch, LaborSemester, Level, OwnedCosmetic, PointsAdjustment,
)


def thumb(image, size=40, round_=True):
    if not image:
        return '-'
    radius = '50%' if round_ else '4px'
    return format_html('<img src="{}" style="height:{}px;width:{}px;border-radius:{};object-fit:cover">',
                       image.url, size, size, radius)


@admin.register(Level)
class LevelAdmin(admin.ModelAdmin):
    list_display = ('name', 'min_points')


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ('icon', 'title', 'rule', 'threshold', 'bonus_points', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    list_display_links = ('title',)
    list_filter = ('rule', 'is_active')


@admin.register(PointsAdjustment)
class PointsAdjustmentAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'recipient', 'amount', 'comment', 'created_by')
    list_filter = ('squad', 'created_at')
    list_select_related = ('user', 'squad', 'created_by')
    search_fields = ('user__last_name', 'user__first_name', 'comment', 'squad__name')
    date_hierarchy = 'created_at'
    autocomplete_fields = ('user', 'squad')
    readonly_fields = ('created_by',)

    @admin.display(description='Кому')
    def recipient(self, adjustment):
        return adjustment.user.full_name if adjustment.user_id else f'отряд «{adjustment.squad}»'

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    # Начисления - это журнал: не удаляем, ошибку исправляют встречной записью со знаком минус.
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Cosmetic)
class CosmeticAdmin(admin.ModelAdmin):
    list_display = ('name', 'kind', 'value', 'price', 'min_level_points', 'admin_only', 'order', 'is_active')
    list_filter = ('kind', 'admin_only', 'is_active')
    list_editable = ('price', 'min_level_points', 'admin_only', 'order', 'is_active')
    search_fields = ('name', 'value')


@admin.register(OwnedCosmetic)
class OwnedCosmeticAdmin(admin.ModelAdmin):
    list_display = ('purchased_at', 'user', 'cosmetic', 'price')
    list_filter = ('cosmetic__kind',)
    list_select_related = ('user', 'cosmetic')
    search_fields = ('user__last_name', 'cosmetic__name')
    readonly_fields = ('user', 'cosmetic', 'price', 'purchased_at')

    # Покупки - тоже журнал: ими тратятся баллы, добавлять или менять их руками нельзя.
    def has_add_permission(self, request):
        return False


@admin.register(Chevron)
class ChevronAdmin(admin.ModelAdmin):
    list_display = ('preview', 'key', 'title')
    list_display_links = ('preview', 'key')
    readonly_fields = ('preview',)
    fields = ('key', 'title', 'image', 'preview')

    @admin.display(description='Картинка')
    def preview(self, chevron):
        return thumb(chevron.image, 48)

    def has_delete_permission(self, request, obj=None):
        return False  # три фиксированных шеврона (РСО, регион, Штаб), их только меняют


@admin.register(LaborSemester)
class LaborSemesterAdmin(admin.ModelAdmin):
    list_display = ('squad', 'year', 'location', 'employer', 'participants_count')
    list_filter = ('year', 'squad')
    list_select_related = ('squad',)
    search_fields = ('squad__name', 'location', 'employer', 'project')
    filter_horizontal = ('participants',)

    def get_queryset(self, request):
        from django.db.models import Count

        return super().get_queryset(request).annotate(n=Count('participants'))

    @admin.display(description='Отработали', ordering='n')
    def participants_count(self, semester):
        return semester.n


@admin.register(ExPatch)
class ExPatchAdmin(admin.ModelAdmin):
    list_display = ('user', 'kind', 'rso_direction', 'level', 'year_from', 'year_to', 'awarded_by')
    list_filter = ('kind', 'level')
    list_select_related = ('user', 'awarded_by')
    search_fields = ('user__last_name', 'user__first_name')
    autocomplete_fields = ('user',)
    readonly_fields = ('awarded_by', 'awarded_at')

    def save_model(self, request, obj, form, change):
        if not obj.awarded_by_id:
            obj.awarded_by = request.user
        super().save_model(request, obj, form, change)
