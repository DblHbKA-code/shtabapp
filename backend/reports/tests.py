from datetime import timedelta
from io import BytesIO

from django.test import TestCase
from django.utils import timezone
from openpyxl import load_workbook
from rest_framework.test import APIClient

from accounts.models import User
from events.models import Event, Participation, Sphere
from org.models import HQPosition, Membership, Squad

from .models import Report

P = Membership.Position


def make_user(username, **kw):
    return User.objects.create_user(username=username, password='x-Pass-12345', **kw)


class ReportTestBase(TestCase):
    def setUp(self):
        self.sport = Sphere.objects.get(name='Спортивное')
        self.volunteer = Sphere.objects.get(name='Добровольческое')
        self.viking = Squad.objects.get(name='Викинг')
        self.pegas = Squad.objects.get(name='Пегас')

        self.hq = make_user('hq', last_name='Штабов', first_name='Олег')
        HQPosition.objects.create(user=self.hq, role=HQPosition.Role.METHODIST)
        self.specialist = make_user('spec', last_name='Спецов', first_name='Пётр')
        HQPosition.objects.create(user=self.specialist, role=HQPosition.Role.SPECIALIST)
        self.viking_cmd = make_user('vcmd', last_name='Викингов', first_name='Олаф')
        Membership.objects.create(user=self.viking_cmd, squad=self.viking, position=P.COMMANDER)
        self.viking_fighter = make_user('vf', last_name='Бойцов', first_name='Иван')
        Membership.objects.create(user=self.viking_fighter, squad=self.viking)
        self.pegas_cmd = make_user('pcmd', last_name='Пегасов', first_name='Глеб')
        Membership.objects.create(user=self.pegas_cmd, squad=self.pegas, position=P.COMMANDER)
        self.pegas_fighter = make_user('pf', last_name='Крылов', first_name='Лев')
        Membership.objects.create(user=self.pegas_fighter, squad=self.pegas)

    def as_user(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def held_event(self, *, squad=None, days_ago=1, sphere=None, attended=(), **kw):
        """Проведённое мероприятие; attended — бойцы с отметкой присутствия."""
        start = timezone.now() - timedelta(days=days_ago, hours=3)
        event = Event.objects.create(
            title=kw.pop('title', 'Событие'), sphere=sphere or self.sport, location='КубГАУ',
            starts_at=start, ends_at=start + timedelta(hours=2), organizer_squad=squad,
            created_by=kw.pop('created_by', self.viking_cmd if squad == self.viking else self.hq),
            status=Event.Status.PUBLISHED, **kw,
        )
        for user in attended:
            Participation.objects.create(
                event=event, user=user, squad=user.memberships.get().squad, attended=True,
            )
        return event


class ReportFlowTests(ReportTestBase):
    def test_full_cycle(self):
        event = self.held_event(squad=self.viking, attended=[self.viking_fighter, self.pegas_fighter])
        client = self.as_user(self.viking_cmd)
        url = f'/api/reports/{event.id}/'

        data = client.get(url).data
        self.assertEqual(data['status'], 'missing')
        self.assertEqual(data['participants_count'], 2)
        self.assertTrue(data['permissions']['can_edit'])

        resp = client.patch(url, {
            'description': 'Сыграли 6 матчей', 'links': ['https://vk.com/wall-1_1'],
            'external_participants': 15,
        }, format='json')
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data['status'], 'draft')
        self.assertEqual(resp.data['total_participants'], 17)

        resp = client.post(f'{url}submit/')
        self.assertEqual(resp.data['status'], 'submitted')
        # после сдачи автор менять не может
        self.assertEqual(client.patch(url, {'description': 'x'}, format='json').status_code, 400)
        # принимает Штаб, а не командир
        self.assertEqual(client.post(f'{url}accept/').status_code, 403)

        resp = self.as_user(self.hq).post(f'{url}return/', {'comment': 'Добавьте ссылку на пост в ТГ'})
        self.assertEqual(resp.data['status'], 'returned')
        resp = client.post(f'{url}submit/')
        self.assertEqual(resp.data['status'], 'submitted')
        resp = self.as_user(self.hq).post(f'{url}accept/')
        self.assertEqual(resp.data['status'], 'accepted')

    def test_not_before_event_ends(self):
        start = timezone.now() + timedelta(days=1)
        event = Event.objects.create(
            title='Будет', sphere=self.sport, location='x', starts_at=start,
            ends_at=start + timedelta(hours=1), created_by=self.hq, status=Event.Status.PUBLISHED,
        )
        self.assertEqual(self.as_user(self.hq).get(f'/api/reports/{event.id}/').status_code, 400)

    def test_submit_requires_description_and_participants(self):
        event = self.held_event(squad=self.viking)
        client = self.as_user(self.viking_cmd)
        resp = client.post(f'/api/reports/{event.id}/submit/')
        self.assertEqual(resp.status_code, 400)
        client.patch(f'/api/reports/{event.id}/', {'description': 'Было'}, format='json')
        resp = client.post(f'/api/reports/{event.id}/submit/')
        self.assertEqual(resp.status_code, 400)  # никого не отметили и внешних нет

    def test_only_organizer_writes(self):
        event = self.held_event(squad=self.viking, attended=[self.pegas_fighter])
        resp = self.as_user(self.pegas_cmd).patch(f'/api/reports/{event.id}/', {'description': 'x'}, format='json')
        self.assertEqual(resp.status_code, 403)
        resp = self.as_user(self.specialist).patch(f'/api/reports/{event.id}/', {'description': 'x'}, format='json')
        self.assertEqual(resp.status_code, 403)

    def test_bad_link_rejected(self):
        event = self.held_event(squad=self.viking)
        resp = self.as_user(self.viking_cmd).patch(
            f'/api/reports/{event.id}/', {'links': ['не ссылка']}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_accepted_report_locks_attendance(self):
        event = self.held_event(squad=self.viking, attended=[self.viking_fighter])
        Report.objects.create(event=event, description='x', status=Report.Status.ACCEPTED)
        p = event.participations.get()
        resp = self.as_user(self.viking_cmd).post(
            f'/api/events/{event.id}/attendance/', {'items': [{'id': p.id, 'attended': False}]}, format='json')
        self.assertEqual(resp.status_code, 403)
        # и интерфейс не предлагает отмечать (раньше флаг не учитывал блокировку)
        for user in (self.viking_cmd, self.hq):
            perms = self.as_user(user).get(f'/api/events/{event.id}/').data['permissions']
            self.assertFalse(perms['can_mark_attendance'])
            self.assertEqual(perms['registrable_squad_ids'], [])

    def test_overdue(self):
        event = self.held_event(squad=self.viking, days_ago=5)
        data = self.as_user(self.viking_cmd).get(f'/api/events/{event.id}/').data
        self.assertTrue(data['report']['overdue'])
        self.assertEqual(data['report']['status'], 'missing')
        fresh = self.held_event(squad=self.viking, days_ago=1)
        self.assertFalse(self.as_user(self.viking_cmd).get(f'/api/events/{fresh.id}/').data['report']['overdue'])


class ReportListTests(ReportTestBase):
    def test_list_and_states(self):
        e1 = self.held_event(title='Своё', squad=self.viking, days_ago=5)
        e2 = self.held_event(title='Сданное', squad=self.viking)
        Report.objects.create(event=e2, description='x', status=Report.Status.SUBMITTED)
        self.held_event(title='Пегас', squad=self.pegas)

        titles = lambda user, q='': {r['title'] for r in self.as_user(user).get(f'/api/reports/{q}').data}  # noqa: E731
        self.assertEqual(titles(self.viking_cmd), {'Своё', 'Сданное'})
        self.assertEqual(titles(self.hq), {'Своё', 'Сданное', 'Пегас'})
        self.assertEqual(titles(self.hq, '?state=submitted'), {'Сданное'})
        self.assertEqual(titles(self.hq, '?state=overdue'), {'Своё'})
        self.assertEqual(self.as_user(self.viking_fighter).get('/api/reports/').status_code, 403)
        self.assertIsNotNone(e1)


class DashboardTests(ReportTestBase):
    def test_hq_dashboard(self):
        self.held_event(sphere=self.sport, attended=[self.viking_fighter, self.pegas_fighter])
        self.held_event(sphere=self.volunteer, squad=self.viking, attended=[self.viking_fighter], days_ago=10)
        data = self.as_user(self.hq).get('/api/reports/dashboard/').data
        self.assertEqual(data['totals']['events'], 2)
        self.assertEqual(data['totals']['attendances'], 3)
        self.assertEqual(data['totals']['unique_participants'], 2)
        self.assertEqual(data['reports']['missing'], 2)
        self.assertEqual(len(data['overdue']), 1)
        viking = next(s for s in data['by_squad'] if s['squad'] == 'Викинг')
        self.assertEqual((viking['members'], viking['active_members'], viking['attendances'],
                          viking['organized_events']), (2, 1, 2, 1))
        self.assertEqual({s['sphere'] for s in data['by_sphere']}, {'Спортивное', 'Добровольческое'})

    def test_commander_sees_only_own_squad(self):
        self.held_event(attended=[self.viking_fighter, self.pegas_fighter])
        self.held_event(attended=[self.pegas_fighter])
        data = self.as_user(self.viking_cmd).get('/api/reports/dashboard/').data
        self.assertEqual(data['totals']['events'], 1)
        self.assertEqual(data['totals']['attendances'], 1)
        self.assertEqual([s['squad'] for s in data['by_squad']], ['Викинг'])
        self.assertEqual(self.as_user(self.viking_cmd).get(
            f'/api/reports/dashboard/?squad={self.pegas.id}').status_code, 403)
        self.assertEqual(self.as_user(self.viking_fighter).get('/api/reports/dashboard/').status_code, 403)

    def test_period_filter(self):
        self.held_event(attended=[self.viking_fighter], days_ago=40)
        self.held_event(attended=[self.viking_fighter], days_ago=1)
        since = (timezone.localdate() - timedelta(days=10)).isoformat()
        data = self.as_user(self.hq).get(f'/api/reports/dashboard/?from={since}').data
        self.assertEqual(data['totals']['events'], 1)
        self.assertEqual(self.as_user(self.hq).get('/api/reports/dashboard/?from=вчера').status_code, 400)


class ExcelTests(ReportTestBase):
    def rows(self, resp, sheet):
        self.assertEqual(resp.status_code, 200, getattr(resp, 'data', None))
        wb = load_workbook(BytesIO(resp.content))
        return [list(r) for r in wb[sheet].iter_rows(values_only=True)], wb

    def setUp(self):
        super().setUp()
        self.viking_fighter.study_group = 'АГ2401'
        self.viking_fighter.save()

    def test_event_export_default_columns_without_header_block(self):
        event = self.held_event(squad=self.viking, attended=[self.viking_fighter, self.pegas_fighter])
        rows, wb = self.rows(self.as_user(self.viking_cmd).get(f'/api/reports/{event.id}/export/'), 'Участники')
        self.assertEqual(wb.sheetnames, ['Участники'])
        self.assertEqual(rows[0], ['№', 'ФИО', 'Группа'])  # таблица с первой строки
        self.assertEqual(rows[1:], [[1, 'Бойцов Иван', 'АГ2401'], [2, 'Крылов Лев', None]])
        self.assertEqual(self.as_user(self.pegas_cmd).get(f'/api/reports/{event.id}/export/').status_code, 403)

    def test_event_export_chosen_columns_in_fixed_order(self):
        event = self.held_event(squad=self.viking, attended=[self.viking_fighter])
        resp = self.as_user(self.viking_cmd).get(f'/api/reports/{event.id}/export/?fields=squad,full_name,role')
        rows, _ = self.rows(resp, 'Участники')
        self.assertEqual(rows, [['ФИО', 'Отряд', 'Роль'], ['Бойцов Иван', 'Викинг', 'Участник']])

    def test_unknown_or_summary_only_field_rejected(self):
        event = self.held_event(squad=self.viking, attended=[self.viking_fighter])
        client = self.as_user(self.viking_cmd)
        self.assertEqual(client.get(f'/api/reports/{event.id}/export/?fields=password').status_code, 400)
        self.assertEqual(client.get(f'/api/reports/{event.id}/export/?fields=event').status_code, 400)

    def test_summary_export_selected_events(self):
        e1 = self.held_event(title='Первое', attended=[self.viking_fighter])
        e2 = self.held_event(title='Второе', attended=[self.pegas_fighter])
        self.held_event(title='Третье')
        resp = self.as_user(self.hq).get(f'/api/reports/export/?events={e1.id},{e2.id}')
        rows, wb = self.rows(resp, 'Участники')
        self.assertEqual(wb.sheetnames, ['Участники', 'Мероприятия', 'По сферам'])
        self.assertEqual(rows[0], ['№', 'Дата', 'Мероприятие', 'ФИО', 'Группа'])
        self.assertEqual(sorted(r[3] for r in rows[1:]), ['Бойцов Иван', 'Крылов Лев'])
        titles = [r[2] for r in wb['Мероприятия'].iter_rows(min_row=2, values_only=True)]
        self.assertEqual(sorted(titles), ['Второе', 'Первое'])

    def test_commander_summary_only_own_fighters(self):
        self.held_event(attended=[self.viking_fighter, self.pegas_fighter])
        rows, _ = self.rows(self.as_user(self.viking_cmd).get('/api/reports/export/?fields=full_name'), 'Участники')
        self.assertEqual(rows, [['ФИО'], ['Бойцов Иван']])

    def test_empty_summary(self):
        self.assertEqual(self.as_user(self.hq).get('/api/reports/export/').status_code, 400)

