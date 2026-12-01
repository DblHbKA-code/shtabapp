from django.conf import settings
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Notification, PushSubscription
from .services import push_enabled


def _item(n: Notification):
    return {'id': n.id, 'kind': n.kind, 'title': n.title, 'body': n.body, 'url': n.url,
            'created_at': n.created_at, 'read': n.read_at is not None}


@api_view(['GET'])
def notifications(request):
    qs = request.user.notifications.all()
    return Response({
        'unread': qs.filter(read_at__isnull=True).count(),
        'results': [_item(n) for n in qs[:50]],
    })


@api_view(['POST'])
def mark_read(request):
    """{ids: [...]} - отметить эти; без ids - все."""
    qs = request.user.notifications.filter(read_at__isnull=True)
    ids = request.data.get('ids')
    if isinstance(ids, list):
        qs = qs.filter(id__in=[i for i in ids if isinstance(i, int)])
    count = qs.update(read_at=timezone.now())
    return Response({'marked': count})


@api_view(['GET'])
def push_key(request):
    return Response({'enabled': push_enabled(), 'public_key': settings.VAPID_PUBLIC_KEY or None})


class SubscriptionSerializer(serializers.Serializer):
    endpoint = serializers.URLField(max_length=500)
    keys = serializers.DictField(child=serializers.CharField(max_length=200))

    def validate_keys(self, keys):
        if not keys.get('p256dh') or not keys.get('auth'):
            raise serializers.ValidationError('Нужны ключи p256dh и auth.')
        return keys


@api_view(['POST', 'DELETE'])
def push_subscription(request):
    if request.method == 'DELETE':
        endpoint = request.data.get('endpoint', '')
        PushSubscription.objects.filter(user=request.user, endpoint=endpoint).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    data = SubscriptionSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    v = data.validated_data
    PushSubscription.objects.update_or_create(
        endpoint=v['endpoint'],
        defaults={'user': request.user, 'p256dh': v['keys']['p256dh'], 'auth': v['keys']['auth'],
                  'user_agent': request.headers.get('User-Agent', '')[:300]},
    )
    return Response(status=status.HTTP_201_CREATED)
