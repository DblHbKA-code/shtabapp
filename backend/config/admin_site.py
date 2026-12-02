"""Сайт администрирования: заголовки и порядок разделов по смыслу, а не по алфавиту."""

from django.contrib import admin


class ShtabAdminSite(admin.AdminSite):
    site_header = 'Штаб СО КубГАУ'
    site_title = 'Штаб СО КубГАУ'
    index_title = 'Администрирование'
    site_url = '/'

    # сверху то, чем пользуются чаще всего; технические разделы - внизу
    app_order = ['accounts', 'org', 'events', 'reports', 'gamification', 'notifications', 'audit']

    def get_app_list(self, request, app_label=None):
        apps = super().get_app_list(request, app_label)
        order = {label: i for i, label in enumerate(self.app_order)}
        return sorted(apps, key=lambda app: order.get(app['app_label'], len(order)))
