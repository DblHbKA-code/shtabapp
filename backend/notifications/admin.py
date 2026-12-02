from django.contrib import admin

from .events import cleanup_notifications
from .models import Notification, PushSubscription


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'kind', 'title', 'read_at')
    list_filter = ('kind', 'created_at')
    list_select_related = ('user',)
    search_fields = ('title', 'user__last_name', 'user__username')
    date_hierarchy = 'created_at'
    actions = ['clean_old']

    # Уведомления создаёт система; в админке их только смотрят и чистят.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @admin.action(description='Удалить прочитанные старше 60 дней и любые старше 180')
    def clean_old(self, request, queryset):
        self.message_user(request, f'Удалено: {cleanup_notifications()}')


@admin.register(PushSubscription)
class PushSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'user_agent')
    list_select_related = ('user',)
    search_fields = ('user__last_name', 'user__username')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
