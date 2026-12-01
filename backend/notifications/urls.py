from django.urls import path

from . import views

urlpatterns = [
    path('', views.notifications),
    path('read/', views.mark_read),
    path('push/key/', views.push_key),
    path('push/subscription/', views.push_subscription),
]
