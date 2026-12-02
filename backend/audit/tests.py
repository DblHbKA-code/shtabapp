from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from org.models import HQPosition, Membership, Squad

from .models import AuditLog


class AuditTests(TestCase):
    def setUp(self):
        self.squad = Squad.objects.create(name='Ермак', direction='sso')
        self.head = User.objects.create_user('hq', password='x-Pass-12345', last_name='Штабов', first_name='Олег')
        HQPosition.objects.create(user=self.head, role=HQPosition.Role.COMMANDER)
        self.client = APIClient()
        self.client.force_authenticate(self.head)

    def test_successful_change_is_logged(self):
        response = self.client.post(f'/api/org/squads/{self.squad.pk}/members/', {
            'last_name': 'Новиков', 'first_name': 'Иван'}, format='json')
        self.assertEqual(response.status_code, 201)
        entry = AuditLog.objects.get()
        self.assertEqual(entry.actor, self.head)
        self.assertEqual(entry.actor_name, 'Штабов Олег')
        self.assertIn('аккаунт', entry.label)

    def test_reads_and_failures_are_not_logged(self):
        self.client.get('/api/org/squads/')
        self.client.post('/api/org/squads/', {}, format='json')  # ошибка валидации
        self.assertEqual(AuditLog.objects.count(), 0)

    def test_notification_reads_are_not_logged(self):
        self.client.post('/api/notifications/read/', {}, format='json')
        self.assertEqual(AuditLog.objects.count(), 0)

    def test_log_is_read_only_in_admin(self):
        from django.contrib import admin
        model_admin = admin.site._registry[AuditLog]
        request = type('R', (), {'user': self.head})()
        self.assertFalse(model_admin.has_add_permission(request))
        self.assertFalse(model_admin.has_change_permission(request))
        self.assertFalse(model_admin.has_delete_permission(request))


class AuditFailureTests(TestCase):
    def test_journal_failure_does_not_break_the_action(self):
        from unittest import mock
        squad = Squad.objects.create(name='Ермак', direction='sso')
        head = User.objects.create_user('hq', password='x-Pass-12345', last_name='Ш', first_name='О')
        HQPosition.objects.create(user=head, role=HQPosition.Role.COMMANDER)
        client = APIClient()
        client.force_authenticate(head)
        with mock.patch('audit.middleware.AuditLog.objects.create', side_effect=RuntimeError('db')):
            with self.assertLogs('audit.middleware', level='ERROR'):
                response = client.post(f'/api/org/squads/{squad.pk}/members/',
                                       {'last_name': 'Н', 'first_name': 'И'}, format='json')
        self.assertEqual(response.status_code, 201)
