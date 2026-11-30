from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from org.models import HQPosition, Membership, Squad

from .models import Event, EventTask, Participation, Sphere

P = Membership.Position


def make_user(username, **kw):
    return User.objects.create_user(username=username, password='x-Pass-12345', **kw)


class EventTestBase(TestCase):
    def setUp(self):
        self.sphere = Sphere.objects.get(name='Спортивное')
        self.viking = Squad.objects.get(name='Викинг')
        self.pegas = Squad.objects.get(name='Пегас')

        self.hq = make_user('hq', last_name='Штабов', first_name='Олег')
        HQPosition.objects.create(user=self.hq, role=HQPosition.Role.COMMANDER)
        self.dir_head = make_user('dir', last_name='Спортов', first_name='Ян')
        HQPosition.objects.create(user=self.dir_head, role=HQPosition.Role.DIRECTION_HEAD, direction='Спорт')
        self.specialist = make_user('spec', last_name='Спецов', first_name='Пётр')
        HQPosition.objects.create(user=self.specialist, role=HQPosition.Role.SPECIALIST)

        self.viking_cmd = make_user('vcmd', last_name='Викингов', first_name='Олаф')
        Membership.objects.create(user=self.viking_cmd, squad=self.viking, position=P.COMMANDER)
        self.viking_fighter = make_user('vf', last_name='Бойцов', first_name='Иван')
        Membership.objects.create(user=self.viking_fighter, squad=self.viking, position=P.FIGHTER)
        self.viking_fighter2 = make_user('vf2', last_name='Второй', first_name='Пётр')
        Membership.objects.create(user=self.viking_fighter2, squad=self.viking, position=P.FIGHTER)
        self.pegas_cmd = make_user('pcmd', last_name='Пегасов', first_name='Глеб')
        Membership.objects.create(user=self.pegas_cmd, squad=self.pegas, position=P.COMMANDER)
        self.pegas_fighter = make_user('pf', last_name='Крылов', first_name='Лев')
        Membership.objects.create(user=self.pegas_fighter, squad=self.pegas, position=P.FIGHTER)

    def as_user(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def payload(self, **kw):
        start = timezone.now() + timedelta(days=3)
        data = {
            'title': 'Турнир по волейболу', 'sphere': self.sphere.id, 'location': 'Спорткомплекс КубГАУ',
            'starts_at': start.isoformat(), 'ends_at': (start + timedelta(hours=3)).isoformat(),
            'organizer_squad': None,
        }
        data.update(kw)
        return data

    def make_event(self, *, squad=None, started=False, **kw):
        start = timezone.now() + (timedelta(hours=-1) if started else timedelta(days=3))
        defaults = dict(
            title='Событие', sphere=self.sphere, location='КубГАУ', starts_at=start,
            ends_at=start + timedelta(hours=3), organizer_squad=squad, created_by=self.hq,
            status=Event.Status.PUBLISHED,
        )
        defaults.update(kw)
        return Event.objects.create(**defaults)


class LifecycleTests(EventTestBase):
    def test_squad_event_needs_approval(self):
        client = self.as_user(self.viking_cmd)
        resp = client.post('/api/events/', self.payload(organizer_squad=self.viking.id), format='json')
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertEqual(resp.data['status'], 'draft')
        event_id = resp.data['id']

        resp = client.post(f'/api/events/{event_id}/submit/')
        self.assertEqual(resp.data['status'], 'pending')

        # командир другого отряда не видит неопубликованное (404: не раскрываем, что оно есть)
        self.assertEqual(self.as_user(self.pegas_cmd).get(f'/api/events/{event_id}/').status_code, 404)
        self.assertEqual(self.as_user(self.viking_cmd).post(f'/api/events/{event_id}/approve/').status_code, 403)

        resp = self.as_user(self.dir_head).post(f'/api/events/{event_id}/approve/')
        self.assertEqual(resp.data['status'], 'published')
        self.assertEqual(self.as_user(self.pegas_fighter).get(f'/api/events/{event_id}/').status_code, 200)

    def test_reject_requires_comment(self):
        event = self.make_event(squad=self.viking, status=Event.Status.PENDING, created_by=self.viking_cmd)
        client = self.as_user(self.hq)
        self.assertEqual(client.post(f'/api/events/{event.id}/reject/', {}).status_code, 400)
        resp = client.post(f'/api/events/{event.id}/reject/', {'comment': 'Перенесите на субботу'})
        self.assertEqual(resp.data['status'], 'rejected')
        self.assertEqual(resp.data['review_comment'], 'Перенесите на субботу')
        # после доработки можно отправить снова
        resp = self.as_user(self.viking_cmd).post(f'/api/events/{event.id}/submit/')
        self.assertEqual(resp.data['status'], 'pending')
        self.assertEqual(resp.data['review_comment'], '')

    def test_hq_event_published_on_submit(self):
        resp = self.as_user(self.dir_head).post('/api/events/', self.payload(), format='json')
        self.assertEqual(resp.status_code, 201)
        resp = self.as_user(self.dir_head).post(f"/api/events/{resp.data['id']}/submit/")
        self.assertEqual(resp.data['status'], 'published')

    def test_who_can_create(self):
        self.assertEqual(self.as_user(self.viking_cmd).post('/api/events/', self.payload(), format='json').status_code, 400)
        self.assertEqual(self.as_user(self.specialist).post('/api/events/', self.payload(), format='json').status_code, 400)
        self.assertEqual(self.as_user(self.viking_fighter).post(
            '/api/events/', self.payload(organizer_squad=self.viking.id), format='json').status_code, 400)
        self.assertEqual(self.as_user(self.viking_cmd).post(
            '/api/events/', self.payload(organizer_squad=self.pegas.id), format='json').status_code, 400)

    def test_end_before_start_rejected(self):
        start = timezone.now() + timedelta(days=1)
        resp = self.as_user(self.hq).post('/api/events/', self.payload(
            starts_at=start.isoformat(), ends_at=(start - timedelta(hours=1)).isoformat()), format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('ends_at', resp.data)

    def test_cannot_delete_published(self):
        event = self.make_event()
        self.assertEqual(self.as_user(self.hq).delete(f'/api/events/{event.id}/').status_code, 400)
        resp = self.as_user(self.hq).post(f'/api/events/{event.id}/cancel/')
        self.assertEqual(resp.data['status'], 'cancelled')

    def test_list_hides_drafts_from_fighters(self):
        self.make_event(title='Черновик', status=Event.Status.DRAFT)
        self.make_event(title='Открытое')
        titles = {e['title'] for e in self.as_user(self.viking_fighter).get('/api/events/').data['results']}
        self.assertEqual(titles, {'Открытое'})
        titles = {e['title'] for e in self.as_user(self.specialist).get('/api/events/').data['results']}
        self.assertEqual(titles, {'Открытое', 'Черновик'})

    def test_scope_filter(self):
        self.make_event(title='Будет')
        past_start = timezone.now() - timedelta(days=5)
        self.make_event(title='Было', starts_at=past_start, ends_at=past_start + timedelta(hours=2))
        client = self.as_user(self.viking_fighter)
        self.assertEqual([e['title'] for e in client.get('/api/events/?scope=upcoming').data['results']], ['Будет'])
        self.assertEqual([e['title'] for e in client.get('/api/events/?scope=past').data['results']], ['Было'])


class RegistrationTests(EventTestBase):
    def url(self, event):
        return f'/api/events/{event.id}/participants/'

    def test_self_registration(self):
        event = self.make_event(registration_mode=Event.RegistrationMode.SELF)
        resp = self.as_user(self.viking_fighter).post(self.url(event), {}, format='json')
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data[0]['squad'], self.viking.id)
        # повторно нельзя
        self.assertEqual(self.as_user(self.viking_fighter).post(self.url(event), {}, format='json').status_code, 400)
        detail = self.as_user(self.viking_fighter).get(f'/api/events/{event.id}/').data
        self.assertEqual(detail['participants_count'], 1)
        self.assertIsNotNone(detail['my_participation'])

    def test_self_registration_blocked_in_command_mode(self):
        event = self.make_event(registration_mode=Event.RegistrationMode.COMMAND)
        resp = self.as_user(self.viking_fighter).post(self.url(event), {}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_capacity(self):
        event = self.make_event(capacity=1)
        self.as_user(self.viking_fighter).post(self.url(event), {}, format='json')
        resp = self.as_user(self.pegas_fighter).post(self.url(event), {}, format='json')
        self.assertEqual(resp.status_code, 400)
        resp = self.as_user(self.viking_cmd).post(self.url(event), {'user_ids': [self.viking_fighter2.id]}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_closed_squad_event(self):
        event = self.make_event(squad=self.viking, open_to_all_squads=False)
        self.assertEqual(self.as_user(self.pegas_fighter).post(self.url(event), {}, format='json').status_code, 400)
        self.assertEqual(self.as_user(self.viking_fighter).post(self.url(event), {}, format='json').status_code, 201)

    def test_command_registers_own_squad_only(self):
        event = self.make_event()
        client = self.as_user(self.viking_cmd)
        resp = client.post(self.url(event), {'user_ids': [self.viking_fighter.id, self.viking_fighter2.id]}, format='json')
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(len(resp.data), 2)
        resp = client.post(self.url(event), {'user_ids': [self.pegas_fighter.id]}, format='json')
        self.assertEqual(resp.status_code, 403)

    def test_self_unregister_before_start(self):
        event = self.make_event()
        pid = self.as_user(self.viking_fighter).post(self.url(event), {}, format='json').data[0]['id']
        resp = self.as_user(self.viking_fighter).delete(f'{self.url(event)}{pid}/')
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(Participation.objects.exists())

    def test_other_squad_command_cannot_unregister(self):
        event = self.make_event()
        pid = self.as_user(self.viking_fighter).post(self.url(event), {}, format='json').data[0]['id']
        self.assertEqual(self.as_user(self.pegas_cmd).delete(f'{self.url(event)}{pid}/').status_code, 403)


class AttendanceTests(EventTestBase):
    def register(self, event, *users):
        return [
            Participation.objects.create(event=event, user=u, squad=u.memberships.get().squad)
            for u in users
        ]

    def mark(self, user, event, items):
        return self.as_user(user).post(f'/api/events/{event.id}/attendance/', {'items': items}, format='json')

    def test_cannot_mark_before_start(self):
        event = self.make_event()
        (p,) = self.register(event, self.viking_fighter)
        self.assertEqual(self.mark(self.viking_cmd, event, [{'id': p.id, 'attended': True}]).status_code, 403)

    def test_command_marks_own_squad(self):
        event = self.make_event(started=True)
        p_v, p_p = self.register(event, self.viking_fighter, self.pegas_fighter)
        resp = self.mark(self.viking_cmd, event, [{'id': p_v.id, 'attended': True, 'role': 'winner'}])
        self.assertEqual(resp.status_code, 200)
        p_v.refresh_from_db()
        self.assertTrue(p_v.attended)
        self.assertEqual(p_v.role, 'winner')
        self.assertEqual(p_v.marked_by, self.viking_cmd)
        # чужой отряд нельзя, и запрос целиком не применяется
        resp = self.mark(self.viking_cmd, event, [{'id': p_p.id, 'attended': True}])
        self.assertEqual(resp.status_code, 403)
        p_p.refresh_from_db()
        self.assertFalse(p_p.attended)

    def test_hq_staff_marks_on_hq_event(self):
        event = self.make_event(started=True)
        (p,) = self.register(event, self.pegas_fighter)
        self.assertEqual(self.mark(self.specialist, event, [{'id': p.id, 'attended': True}]).status_code, 200)

    def test_hq_specialist_cannot_mark_on_squad_event(self):
        event = self.make_event(squad=self.viking, started=True)
        (p,) = self.register(event, self.pegas_fighter)
        self.assertEqual(self.mark(self.specialist, event, [{'id': p.id, 'attended': True}]).status_code, 403)

    def test_command_can_add_latecomer_after_start(self):
        event = self.make_event(started=True)
        resp = self.as_user(self.viking_cmd).post(
            f'/api/events/{event.id}/participants/', {'user_ids': [self.viking_fighter.id]}, format='json')
        self.assertEqual(resp.status_code, 201)

    def test_attended_cannot_be_removed(self):
        event = self.make_event(started=True)
        (p,) = self.register(event, self.viking_fighter)
        self.mark(self.viking_cmd, event, [{'id': p.id, 'attended': True}])
        resp = self.as_user(self.viking_cmd).delete(f'/api/events/{event.id}/participants/{p.id}/')
        self.assertEqual(resp.status_code, 400)


class TaskTests(EventTestBase):
    def test_tasks_flow(self):
        event = self.make_event(squad=self.viking, created_by=self.viking_cmd)
        resp = self.as_user(self.viking_cmd).post(f'/api/events/{event.id}/tasks/', {
            'title': 'Забронировать зал', 'assignee': self.viking_fighter.id,
            'due_date': (timezone.localdate() + timedelta(days=1)).isoformat(),
        })
        self.assertEqual(resp.status_code, 201)
        task_id = resp.data['id']

        # ответственный видит задачу у себя и меняет только статус
        mine = self.as_user(self.viking_fighter).get('/api/events/tasks/mine/').data
        self.assertEqual([t['id'] for t in mine], [task_id])
        client = self.as_user(self.viking_fighter)
        self.assertEqual(client.patch(f'/api/events/tasks/{task_id}/', {'status': 'done'}).status_code, 200)
        self.assertEqual(client.patch(f'/api/events/tasks/{task_id}/', {'title': 'Другое'}).status_code, 403)
        self.assertEqual(EventTask.objects.get().status, 'done')
        self.assertEqual(self.as_user(self.viking_fighter).get('/api/events/tasks/mine/').data, [])

    def test_others_cannot_add_tasks(self):
        event = self.make_event(squad=self.viking, created_by=self.viking_cmd)
        resp = self.as_user(self.pegas_cmd).post(f'/api/events/{event.id}/tasks/', {'title': 'x'})
        self.assertEqual(resp.status_code, 403)

    def test_hq_staff_manage_hq_event_tasks(self):
        event = self.make_event()
        resp = self.as_user(self.specialist).post(f'/api/events/{event.id}/tasks/', {'title': 'Афиша'})
        self.assertEqual(resp.status_code, 201)

    def test_spheres_list(self):
        names = [s['name'] for s in self.as_user(self.viking_fighter).get('/api/events/spheres/').data]
        self.assertEqual(names[0], 'Добровольческое')
        self.assertEqual(len(names), 8)
