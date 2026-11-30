from rest_framework.routers import DefaultRouter

from .views import EventTaskViewSet, EventViewSet, SphereViewSet

router = DefaultRouter()
router.register('spheres', SphereViewSet, basename='sphere')
router.register('tasks', EventTaskViewSet, basename='event-task')
router.register('', EventViewSet, basename='event')

urlpatterns = router.urls
