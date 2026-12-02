from datetime import timedelta
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from events.models import Event, EventTask, Participation, Sphere
from org.models import HQPosition, Membership, Squad

from . import events as notify
from .models import Notification, PushSubscription
from .services import notify as send

P = Membership.Position


def make_user(username, **kw):
    return User.objects.create_user(username=username, password='x-Pass-12345', **kw)


class NotifyBase(TestCase):
    def setUp(self):
        self.sphere = Sphere.objects.get(name='Спортивное')
        self.viking = Squad.objects.get(name='Викинг')
        self.pegas = Squad.objects.get(name='Пегас')
        self.hq = make_user('hq', last_name='Штабов', first_name='Олег')
        HQPosition.objects.create(user=self.hq, role=HQPosition.Role.COMMANDER)
        self.cmd = make_user('cmd', last_name='Викингов', first_name='Олаф')
        Membership.objects.create(user=self.cmd, squad=self.viking, position=P.COMMANDER)
        self.ivan = make_user('ivan', last_name='Бойцов', first_name='Иван')
        Membership.objects.create(user=self.ivan, squad=self.viking)
        self.lev = make_user('lev', last_name='Крылов', first_name='Лев')
        Membership.objects.create(user=self.lev, squad=self.pegas)

    def as_user(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def event(self, start_in=timedelta(days=3), **kw):
        start = timezone.now() + start_in
        defaults = dict(title='Турнир', sphere=self.sphere, location='КубГАУ', starts_at=start,
                        ends_at=start + timedelta(hours=2), created_by=self.hq, status=Event.Status.DRAFT)
        defaults.update(kw)
        return Event.objects.create(**defaults)

    def inbox(self, user):
        return list(Notification.objects.filter(user=user).values_list('kind', flat=True))


class EventNotificationTests(NotifyBase):
    def test_published_event_notifies_members_but_not_author(self):
        event = self.event()
        self.as_user(self.hq).post(f'/api/events/{event.id}/submit/')
        self.assertEqual(self.inbox(self.ivan), ['event_new'])
        self.assertEqual(self.inbox(self.lev), ['event_new'])
        self.assertEqual(self.inbox(self.hq), [])

    def test_closed_squad_event_only_own_squad_after_approval(self):
        event = self.event(organizer_squad=self.viking, open_to_all_squads=False, created_by=self.cmd)
        self.as_user(self.cmd).post(f'/api/events/{event.id}/submit/')
        self.assertEqual(Notification.objects.count(), 0)  # пока на согласовании
        self.as_user(self.hq).post(f'/api/events/{event.id}/approve/')
        self.assertEqual(self.inbox(self.ivan), ['event_new'])
        self.assertEqual(self.inbox(self.lev), [])

    def test_registration_by_commander(self):
        event = self.event(status=Event.Status.PUBLISHED)
        self.as_user(self.cmd).post(f'/api/events/{event.id}/participants/',
                                    {'user_ids': [self.ivan.pk, self.cmd.pk]}, format='json')
        self.assertEqual(self.inbox(self.ivan), ['event_registered'])
        self.assertEqual(self.inbox(self.cmd), [])  # себя не уведомляем

    def test_cancel_notifies_participants(self):
        event = self.event(status=Event.Status.PUBLISHED)
        Participation.objects.create(event=event, user=self.ivan, squad=self.viking)
        self.as_user(self.hq).post(f'/api/events/{event.id}/cancel/')
        self.assertEqual(self.inbox(self.ivan), ['event_cancelled'])
        self.assertEqual(self.inbox(self.lev), [])


class TaskNotificationTests(NotifyBase):
    def test_assigned_on_create_and_reassign(self):
        event = self.event(organizer_squad=self.viking, created_by=self.cmd, status=Event.Status.PUBLISHED)
        resp = self.as_user(self.cmd).post(f'/api/events/{event.id}/tasks/', {'title': 'Зал', 'assignee': self.ivan.pk})
        self.assertEqual(self.inbox(self.ivan), ['task_assigned'])
        self.as_user(self.cmd).patch(f'/api/events/tasks/{resp.data["id"]}/', {'title': 'Зал 2'})
        self.assertEqual(len(self.inbox(self.ivan)), 1)  # ответственный не менялся
        self.as_user(self.cmd).patch(f'/api/events/tasks/{resp.data["id"]}/', {'assignee': self.cmd.pk})
        self.assertEqual(self.inbox(self.cmd), [])  # сам себе


class ReminderTests(NotifyBase):
    def test_event_and_task_reminders_once(self):
        soon = self.event(start_in=timedelta(hours=5), status=Event.Status.PUBLISHED)
        later = self.event(start_in=timedelta(days=3), status=Event.Status.PUBLISHED)
        Participation.objects.create(event=soon, user=self.ivan, squad=self.viking)
        Participation.objects.create(event=later, user=self.ivan, squad=self.viking)
        EventTask.objects.create(event=later, title='Афиша', assignee=self.cmd,
                                 due_date=timezone.localdate() + timedelta(days=1))
        EventTask.objects.create(event=later, title='Готово', assignee=self.cmd, status='done',
                                 due_date=timezone.localdate() + timedelta(days=1))
        call_command('send_reminders', stdout=StringIO())
        call_command('send_reminders', stdout=StringIO())  # повтор не дублирует
        self.assertEqual(self.inbox(self.ivan), ['event_reminder'])
        self.assertEqual(self.inbox(self.cmd), ['task_due'])


class ApiTests(NotifyBase):
    def test_list_and_mark_read(self):
        send([self.ivan], 'event_new', 'Первое')
        send([self.ivan], 'event_new', 'Второе')
        client = self.as_user(self.ivan)
        data = client.get('/api/notifications/').data
        self.assertEqual(data['unread'], 2)
        self.assertEqual(data['results'][0]['title'], 'Второе')
        client.post('/api/notifications/read/', {'ids': [data['results'][0]['id']]}, format='json')
        self.assertEqual(client.get('/api/notifications/').data['unread'], 1)
        client.post('/api/notifications/read/', {}, format='json')
        self.assertEqual(client.get('/api/notifications/').data['unread'], 0)
        self.assertEqual(self.as_user(self.lev).get('/api/notifications/').data['results'], [])

    def test_subscription(self):
        body = {'endpoint': 'https://push.example.com/abc', 'keys': {'p256dh': 'k', 'auth': 'a'}}
        client = self.as_user(self.ivan)
        self.assertEqual(client.post('/api/notifications/push/subscription/', body, format='json').status_code, 201)
        self.assertEqual(client.post('/api/notifications/push/subscription/', body, format='json').status_code, 201)
        self.assertEqual(PushSubscription.objects.count(), 1)  # то же устройство не дублируется
        bad = {'endpoint': 'https://push.example.com/x', 'keys': {}}
        self.assertEqual(client.post('/api/notifications/push/subscription/', bad, format='json').status_code, 400)
        client.delete('/api/notifications/push/subscription/', body, format='json')
        self.assertEqual(PushSubscription.objects.count(), 0)

    def test_push_key_disabled_without_vapid(self):
        with override_settings(VAPID_PUBLIC_KEY='', VAPID_PRIVATE_KEY=''):
            self.assertFalse(self.as_user(self.ivan).get('/api/notifications/push/key/').data['enabled'])


@override_settings(VAPID_PUBLIC_KEY='pub', VAPID_PRIVATE_KEY='not-used-send-is-mocked')
class PushSendTests(NotifyBase):
    def test_push_sent_after_commit_and_dead_subscription_removed(self):
        PushSubscription.objects.create(user=self.ivan, endpoint='https://push.example.com/1', p256dh='k', auth='a')
        with mock.patch('notifications.services._send_push') as send_push, \
                mock.patch('notifications.services.threading.Thread') as thread:
            thread.side_effect = lambda target, args, daemon: mock.Mock(start=lambda: target(*args))
            with self.captureOnCommitCallbacks(execute=True):
                send([self.ivan, self.lev], 'event_new', 'Новое', 'Текст', '/events/1')
        send_push.assert_called_once()
        sub_ids, payload = send_push.call_args.args
        self.assertEqual(len(sub_ids), 1)  # подписка есть только у Ивана
        self.assertEqual(payload['url'], '/events/1')

    def test_gone_subscription_deleted(self):
        from pywebpush import WebPushException

        from .services import _send_push
        sub = PushSubscription.objects.create(user=self.ivan, endpoint='https://push.example.com/2', p256dh='k', auth='a')
        gone = WebPushException('gone', response=mock.Mock(status_code=410))
        with mock.patch('pywebpush.webpush', side_effect=gone), mock.patch('notifications.services._vapid'):
            _send_push([sub.id], {'title': 'x'})
        self.assertFalse(PushSubscription.objects.exists())


class HealthTests(TestCase):
    def test_health_is_public(self):
        resp = APIClient().get('/api/health/')
        self.assertEqual((resp.status_code, resp.json()), (200, {'ok': True}))


class VapidCommandTests(TestCase):
    def test_generates_keys(self):
        out = StringIO()
        call_command('generate_vapid', stdout=out)
        lines = dict(line.split('=', 1) for line in out.getvalue().split())
        self.assertEqual(len(lines['VAPID_PUBLIC_KEY']), 87)  # 65 байт без padding
        self.assertEqual(len(lines['VAPID_PRIVATE_KEY']), 43)  # 32 байта
        # закрытый ключ читается так же, как при отправке, и даёт тот же открытый ключ
        from base64 import urlsafe_b64encode

        from cryptography.hazmat.primitives import serialization
        with override_settings(VAPID_PRIVATE_KEY=lines['VAPID_PRIVATE_KEY']):
            from .services import _vapid
            public = _vapid().public_key.public_bytes(
                serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        self.assertEqual(urlsafe_b64encode(public).rstrip(b'=').decode(), lines['VAPID_PUBLIC_KEY'])


class MonitorTests(TestCase):
    def test_alert_after_repeated_failures_and_on_recovery(self):
        from .monitor import Watcher
        sent = []
        watcher = Watcher(sent.append, fails_before_alert=3)
        for healthy in (False, False):
            watcher.check(healthy)
        self.assertEqual(sent, [])  # единичные сбои не тревожат
        watcher.check(False)
        watcher.check(False)
        self.assertEqual(len(sent), 1)  # о падении сообщено один раз
        watcher.check(True)
        self.assertEqual(len(sent), 2)
        self.assertIn('снова', sent[1])

    def test_short_blip_is_forgiven(self):
        from .monitor import Watcher
        sent = []
        watcher = Watcher(sent.append, fails_before_alert=3)
        for healthy in (False, False, True, False, False, True):
            watcher.check(healthy)
        self.assertEqual(sent, [])
