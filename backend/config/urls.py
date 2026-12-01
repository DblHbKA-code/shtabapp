from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from .health import health

admin.site.site_header = 'Штаб СО КубГАУ'
admin.site.site_title = 'Штаб СО КубГАУ'
admin.site.index_title = 'Администрирование'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.urls')),
    path('api/org/', include('org.urls')),
    path('api/events/', include('events.urls')),
    path('api/reports/', include('reports.urls')),
    path('api/game/', include('gamification.urls')),
    path('api/notifications/', include('notifications.urls')),
    path('api/health/', health),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
