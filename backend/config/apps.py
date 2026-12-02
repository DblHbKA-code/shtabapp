from django.contrib.admin.apps import AdminConfig


class ShtabAdminConfig(AdminConfig):
    """Подключает свой сайт администрирования вместо стандартного."""

    default_site = 'config.admin_site.ShtabAdminSite'
