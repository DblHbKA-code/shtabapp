"""Проверка загружаемых картинок (значки мероприятий, эмблемы отрядов)."""

from rest_framework import serializers
from rest_framework.exceptions import ValidationError

MAX_IMAGE_BYTES = 2 * 1024 * 1024


class _ImageSerializer(serializers.Serializer):
    image = serializers.ImageField()  # Pillow проверяет, что это действительно картинка


def validated_image(request):
    data = _ImageSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    image = data.validated_data['image']
    if image.size > MAX_IMAGE_BYTES:
        raise ValidationError({'image': 'Картинка больше 2 МБ.'})
    return image
