from rest_framework.routers import DefaultRouter

from .views import HQPositionViewSet, MembershipViewSet, SquadViewSet, UserViewSet

router = DefaultRouter()
router.register('squads', SquadViewSet, basename='squad')
router.register('memberships', MembershipViewSet, basename='membership')
router.register('hq-positions', HQPositionViewSet, basename='hq-position')
router.register('users', UserViewSet, basename='user')

urlpatterns = router.urls
