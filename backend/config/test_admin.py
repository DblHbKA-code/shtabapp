"""Тесты админки: страницы открываются, защита от опасных удалений, массовые действия, запросы."""

from datetime import date, timedelta

from django.contrib import admin
from django.contrib.messages import get_messages
from django.db import connection
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from events.models import Event, EventTask, Participation, Sphere
from gamification.looks import owned_ids
from gamification.models import Cosmetic, ExPatch, LaborSemester, OwnedCosmetic, PointsAdjustment, UserLook
from notifications.events import cleanup_notifications
from notifications.models import Notification, PushSubscription
from org.models import HQPosition, Membership, Squad
from reports.models import Report

P = Membership.Position


def make_user(username, **kw):
    return User.objects.create_user(username=username, password='x-Pass-12345', **kw)


class AdminBase(TestCase):
    def setUp(self):
        self.root = make_user('root', last_name='Админов', first_name='Админ', is_staff=True, is_superuser=True)
        self.client = Client()
        self.client.force_login(self.root)
        self.sphere = Sphere.objects.get(name='Спортивное')
        self.viking = Squad.objects.get(name='Викинг')
        self.pegas = Squad.objects.get(name='Пегас')
        self.cmd = make_user('cmd', last_name='Викингов', first_name='Олаф')
        Membership.objects.create(user=self.cmd, squad=self.viking, position=P.COMMANDER)
        self.ivan = make_user('ivan', last_name='Бойцов', first_name='Иван')
        Membership.objects.create(user=self.ivan, squad=self.viking)

    def url(self, model, name, *args):
        return reverse(f'admin:{model._meta.app_label}_{model._meta.model_name}_{name}', args=args)

    def messages(self, response):
        return [str(m) for m in get_messages(response.wsgi_request)]

    def event(self, **kw):
        start = timezone.now() - timedelta(days=1)
        defaults = dict(title='Турнир', sphere=self.sphere, location='КубГАУ', starts_at=start,
                        ends_at=start + timedelta(hours=2), created_by=self.root, status=Event.Status.PUBLISHED)
        defaults.update(kw)
        return Event.objects.create(**defaults)


class SmokeTests(AdminBase):
    def populate(self):
        event = self.event()
        Participation.objects.create(event=event, user=self.ivan, squad=self.viking, attended=True)
        EventTask.objects.create(event=event, title='Афиша', assignee=self.cmd)
        Report.objects.create(event=event, description='Ок', links=['https://vk.com/x'], external_participants=2)
        PointsAdjustment.objects.create(user=self.ivan, amount=5, comment='за помощь', created_by=self.root)
        PointsAdjustment.objects.create(squad=self.viking, amount=10, comment='конкурс', created_by=self.root)
        semester = LaborSemester.objects.create(squad=self.viking, year=2026, location='Динская')
        semester.participants.add(self.ivan)
        ExPatch.objects.create(user=self.cmd, kind='direction_head', rso_direction='ssho', year_from=2025, year_to=2026)
        HQPosition.objects.create(user=self.cmd, role='direction_head', rso_direction='seo')
        OwnedCosmetic.objects.create(user=self.ivan, cosmetic=Cosmetic.objects.filter(price__gt=0).first(), price=40)
        Notification.objects.create(user=self.ivan, kind='event_new', title='Новое')
        PushSubscription.objects.create(user=self.ivan, endpoint='https://push.example.com/1', p256dh='k', auth='a')

    def test_every_registered_page_opens(self):
        self.populate()
        failures = []
        for model, model_admin in admin.site._registry.items():
            if model._meta.app_label in ('contenttypes', 'sessions', 'admin', 'auth'):
                continue
            checks = [(self.url(model, 'changelist'), 'список')]
            obj = model.objects.first()
            if obj is not None:
                checks.append((self.url(model, 'change', obj.pk), 'карточка'))
            if model_admin.has_add_permission(self.client.get('/').wsgi_request):
                checks.append((self.url(model, 'add'), 'добавление'))
            for url, what in checks:
                response = self.client.get(url)
                if response.status_code != 200:
                    failures.append(f'{model.__name__} {what}: {response.status_code}')
        self.assertEqual(failures, [])

    def test_search_works_in_every_changelist_with_search_fields(self):
        self.populate()
        for model, model_admin in admin.site._registry.items():
            if model_admin.search_fields and model._meta.app_label not in ('contenttypes', 'sessions', 'admin', 'auth'):
                response = self.client.get(self.url(model, 'changelist'), {'q': 'а'})
                self.assertEqual(response.status_code, 200, model.__name__)

    def test_apps_ordered_by_meaning_without_groups(self):
        response = self.client.get(reverse('admin:index'))
        labels = [app['app_label'] for app in response.context['app_list']]
        self.assertEqual(labels[:3], ['accounts', 'org', 'events'])
        self.assertNotIn('auth', labels)  # стандартные группы не нужны

    def test_non_staff_cannot_open_admin(self):
        client = Client()
        client.force_login(self.ivan)
        self.assertEqual(client.get(reverse('admin:index')).status_code, 302)


class QueryCountTests(AdminBase):
    def count(self, model, extra=None):
        with CaptureQueriesContext(connection) as ctx:
            response = self.client.get(self.url(model, 'changelist'), extra or {})
        self.assertEqual(response.status_code, 200)
        return len(ctx)

    def test_users_list_does_not_query_per_row(self):
        small = self.count(User)
        for i in range(15):
            user = make_user(f'u{i}', last_name=f'Тестов{i}', first_name='Т')
            Membership.objects.create(user=user, squad=self.pegas)
            HQPosition.objects.create(user=user, role='specialist')
        self.assertEqual(self.count(User), small)

    def test_squads_list_does_not_query_per_row(self):
        small = self.count(Squad)
        for i in range(10):
            squad = Squad.objects.create(name=f'Новый {i}', direction='sso')
            Membership.objects.create(user=make_user(f's{i}'), squad=squad, position=P.COMMANDER)
        self.assertEqual(self.count(Squad), small)

    def test_events_list_does_not_query_per_row(self):
        self.event()
        small = self.count(Event)
        for i in range(10):
            event = self.event(title=f'Событие {i}')
            Participation.objects.create(event=event, user=self.ivan, squad=self.viking)
            Report.objects.create(event=event, description='x')
        self.assertEqual(self.count(Event), small)


class ProtectionTests(AdminBase):
    def test_squad_cannot_be_deleted(self):
        self.assertFalse(admin.site._registry[Squad].has_delete_permission(self.client.get('/').wsgi_request, self.viking))
        self.assertEqual(self.client.get(self.url(Squad, 'delete', self.viking.pk)).status_code, 403)
        response = self.client.get(self.url(Squad, 'changelist'))
        self.assertNotIn('delete_selected', response.context['action_form'].fields['action'].choices.__str__())
        self.assertTrue(Membership.objects.filter(squad=self.viking).exists())

    def test_user_with_history_cannot_be_deleted_but_clean_one_can(self):
        self.assertEqual(self.client.get(self.url(User, 'delete', self.ivan.pk)).status_code, 403)
        lonely = make_user('lonely')
        self.assertEqual(self.client.get(self.url(User, 'delete', lonely.pk)).status_code, 200)

    def test_published_event_cannot_be_deleted(self):
        event = self.event()
        self.assertEqual(self.client.get(self.url(Event, 'delete', event.pk)).status_code, 403)
        draft = self.event(status=Event.Status.DRAFT, title='Черновик')
        self.assertEqual(self.client.get(self.url(Event, 'delete', draft.pk)).status_code, 200)

    def test_used_sphere_cannot_be_deleted(self):
        self.event()
        self.assertEqual(self.client.get(self.url(Sphere, 'delete', self.sphere.pk)).status_code, 403)

    def test_adjustments_are_a_journal(self):
        adj = PointsAdjustment.objects.create(user=self.ivan, amount=5, comment='x', created_by=self.root)
        self.assertEqual(self.client.get(self.url(PointsAdjustment, 'delete', adj.pk)).status_code, 403)

    def test_notifications_and_purchases_are_not_hand_editable(self):
        self.assertEqual(self.client.get(self.url(Notification, 'add')).status_code, 403)
        self.assertEqual(self.client.get(self.url(PushSubscription, 'add')).status_code, 403)
        bought = OwnedCosmetic.objects.create(
            user=self.ivan, cosmetic=Cosmetic.objects.filter(price__gt=0).first(), price=40)
        self.assertEqual(self.client.get(self.url(OwnedCosmetic, 'delete', bought.pk)).status_code, 403)

    def test_admin_gives_easter_egg_and_takes_it_back(self):
        egg = Cosmetic.objects.get(kind='prefix', admin_only=True)
        resp = self.client.post(self.url(OwnedCosmetic, 'add'), {'user': self.ivan.pk, 'cosmetic': egg.pk})
        self.assertEqual(resp.status_code, 302)
        owned = OwnedCosmetic.objects.get(user=self.ivan, cosmetic=egg)
        self.assertEqual(owned.price, 0)

        self.assertIn(egg.pk, owned_ids(self.ivan.pk))
        look = UserLook.objects.create(user=self.ivan)
        look.equipped.add(egg)

        resp = self.client.post(self.url(OwnedCosmetic, 'delete', owned.pk), {'post': 'yes'})
        self.assertEqual(resp.status_code, 302)
        self.assertNotIn(egg.pk, owned_ids(self.ivan.pk))
        self.assertFalse(look.equipped.exists())


class ActionTests(AdminBase):
    def run_action(self, model, action, ids):
        return self.client.post(self.url(model, 'changelist'),
                                {'action': action, '_selected_action': [str(i) for i in ids]}, follow=True)

    def test_reset_password_shows_temporary_one_and_forces_change(self):
        self.ivan.must_change_password = False
        self.ivan.save()
        response = self.run_action(User, 'reset_passwords', [self.ivan.pk])
        text = ' '.join(self.messages(response))
        self.ivan.refresh_from_db()
        self.assertTrue(self.ivan.must_change_password)
        password = text.split('временный пароль ')[1].split(' ')[0]
        self.assertTrue(self.ivan.check_password(password))
        self.assertFalse(self.ivan.check_password('x-Pass-12345'))

    def test_deactivate_never_locks_out_the_admin(self):
        self.run_action(User, 'deactivate', [self.ivan.pk, self.root.pk])
        self.ivan.refresh_from_db()
        self.root.refresh_from_db()
        self.assertFalse(self.ivan.is_active)
        self.assertTrue(self.root.is_active)
        self.run_action(User, 'activate', [self.ivan.pk])
        self.ivan.refresh_from_db()
        self.assertTrue(self.ivan.is_active)

    def test_approve_publishes_pending_and_notifies(self):
        pending = self.event(status=Event.Status.PENDING, title='На согласовании', created_by=self.cmd)
        draft = self.event(status=Event.Status.DRAFT, title='Черновик')
        self.run_action(Event, 'approve', [pending.pk, draft.pk])
        pending.refresh_from_db()
        draft.refresh_from_db()
        self.assertEqual((pending.status, pending.reviewed_by), (Event.Status.PUBLISHED, self.root))
        self.assertEqual(draft.status, Event.Status.DRAFT)  # согласуются только ожидающие
        self.assertEqual(list(Notification.objects.filter(user=self.ivan).values_list('kind', flat=True)),
                         ['event_new'])

    def test_cancel_notifies_participants(self):
        event = self.event()
        Participation.objects.create(event=event, user=self.ivan, squad=self.viking)
        self.run_action(Event, 'cancel', [event.pk])
        event.refresh_from_db()
        self.assertEqual(event.status, Event.Status.CANCELLED)
        self.assertEqual(list(Notification.objects.filter(user=self.ivan).values_list('kind', flat=True)),
                         ['event_cancelled'])

    def test_disband_and_restore_squad(self):
        self.run_action(Squad, 'disband', [self.pegas.pk])
        self.pegas.refresh_from_db()
        self.assertFalse(self.pegas.is_active)
        self.run_action(Squad, 'restore', [self.pegas.pk])
        self.pegas.refresh_from_db()
        self.assertTrue(self.pegas.is_active)


class FormRulesTests(AdminBase):
    def test_direction_head_requires_direction_in_admin(self):
        resp = self.client.post(self.url(HQPosition, 'add'), {
            'user': self.cmd.pk, 'role': 'direction_head', 'rso_direction': '', 'direction': 'Аграрное',
            'is_active': 'on',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(HQPosition.objects.exists())
        self.assertContains(resp, 'Укажите направление')

    def test_deactivated_membership_gets_leave_date(self):
        membership = Membership.objects.get(user=self.ivan)
        resp = self.client.post(self.url(Membership, 'change', membership.pk), {
            'user': self.ivan.pk, 'squad': self.viking.pk, 'position': 'fighter',
        })
        self.assertEqual(resp.status_code, 302)
        membership.refresh_from_db()
        self.assertFalse(membership.is_active)
        self.assertEqual(membership.left_at, timezone.localdate())

    def test_adjustment_remembers_who_created_it(self):
        resp = self.client.post(self.url(PointsAdjustment, 'add'), {
            'user': self.ivan.pk, 'amount': 15, 'comment': 'Волонтёр месяца',
            'created_at_0': date.today().isoformat(), 'created_at_1': '12:00:00',
        })
        self.assertEqual(resp.status_code, 302, getattr(resp, 'context', None) and resp.context['adminform'].errors)
        self.assertEqual(PointsAdjustment.objects.get().created_by, self.root)

    def test_ex_patch_remembers_who_awarded_it(self):
        resp = self.client.post(self.url(ExPatch, 'add'), {
            'user': self.cmd.pk, 'kind': 'commander', 'level': 'squad', 'rso_direction': '',
            'year_from': 2024, 'year_to': 2025,
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(ExPatch.objects.get().awarded_by, self.root)


class CleanupTests(TestCase):
    def test_cleanup_removes_only_old(self):
        user = make_user('u')
        now = timezone.now()

        def make(days, read):
            n = Notification.objects.create(user=user, kind='event_new', title=f'{days}-{read}',
                                            read_at=now if read else None)
            Notification.objects.filter(pk=n.pk).update(created_at=now - timedelta(days=days))

        make(10, True)    # свежее прочитанное - остаётся
        make(70, True)    # прочитанное старше 60 - удаляется
        make(70, False)   # непрочитанное 70 дней - остаётся
        make(200, False)  # любое старше 180 - удаляется
        self.assertEqual(cleanup_notifications(), 2)
        self.assertEqual(sorted(Notification.objects.values_list('title', flat=True)), ['10-True', '70-False'])
