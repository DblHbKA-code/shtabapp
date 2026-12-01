"""Генерирует пару VAPID-ключей для Web Push. Ключи вставить в .env, в git не коммитить."""

from base64 import urlsafe_b64encode

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from django.core.management.base import BaseCommand


def b64(data: bytes) -> str:
    return urlsafe_b64encode(data).rstrip(b'=').decode()


class Command(BaseCommand):
    help = 'Печатает новые VAPID_PUBLIC_KEY и VAPID_PRIVATE_KEY для .env'

    def handle(self, *args, **options):
        key = ec.generate_private_key(ec.SECP256R1())
        private = key.private_numbers().private_value.to_bytes(32, 'big')
        public = key.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint,
        )
        self.stdout.write(f'VAPID_PUBLIC_KEY={b64(public)}')
        self.stdout.write(f'VAPID_PRIVATE_KEY={b64(private)}')
