from django.test import TestCase
from rest_framework.test import APIClient

from .models import User


class AuthFlowTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='boec1', password='Vremennyi-123', first_name='Иван', last_name='Петров'
        )

    def login(self, password='Vremennyi-123'):
        return self.client.post('/api/auth/token/', {'username': 'boec1', 'password': password})

    def test_login_and_me(self):
        resp = self.login()
        self.assertEqual(resp.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
        me = self.client.get('/api/auth/me/')
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data['full_name'], 'Петров Иван')
        self.assertTrue(me.data['must_change_password'])

    def test_wrong_password_rejected(self):
        self.assertEqual(self.login('wrong').status_code, 401)

    def test_me_requires_auth(self):
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)

    def test_change_password_clears_flag(self):
        token = self.login().data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.post('/api/auth/change-password/', {
            'old_password': 'Vremennyi-123', 'new_password': 'Novyi-Parol-2026',
        })
        self.assertEqual(resp.status_code, 204)
        self.user.refresh_from_db()
        self.assertFalse(self.user.must_change_password)
        self.assertTrue(self.user.check_password('Novyi-Parol-2026'))

    def test_change_password_rejects_wrong_old(self):
        token = self.login().data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.post('/api/auth/change-password/', {
            'old_password': 'nope', 'new_password': 'Novyi-Parol-2026',
        })
        self.assertEqual(resp.status_code, 400)
