from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from events.models import Event, Participation, Sphere
from org.models import Membership, Squad


class AssistantTests(TestCase):
    def setUp(self):
        self.squad = Squad.objects.create(name='Тестовый', direction='sso')
        self.fighter = User.objects.create_user('boec1', password='x-Pass-12345', first_name='Иван')
        Membership.objects.create(user=self.fighter, squad=self.squad, position='fighter')
        self.commander = User.objects.create_user('kom1', password='x-Pass-12345', first_name='Андрей')
        Membership.objects.create(user=self.commander, squad=self.squad, position='commander')
        self.sphere = Sphere.objects.first() or Sphere.objects.create(name='Досуг')

    def event(self, title, hours, status=Event.Status.PUBLISHED, **kw):
        start = timezone.now() + timedelta(hours=hours)
        return Event.objects.create(title=title, sphere=self.sphere, location='Ауд. 1', status=status,
                                    starts_at=start, ends_at=start + timedelta(hours=2),
                                    created_by=self.commander, **kw)

    def get(self, user):
        client = APIClient()
        client.force_authenticate(user)
        response = client.get('/api/assistant/')
        self.assertEqual(response.status_code, 200)
        return response.json()

    def topic(self, data, key):
        return next((t for t in data['topics'] if t['key'] == key), None)

    def test_requires_login(self):
        self.assertEqual(APIClient().get('/api/assistant/').status_code, 401)

    def test_offers_only_published_events_not_yet_joined(self):
        free = self.event('Квиз', 100)
        joined = self.event('Турнир', 120)
        self.event('Черновик', 130, status=Event.Status.DRAFT)
        Participation.objects.create(event=joined, user=self.fighter, squad=self.squad)
        data = self.get(self.fighter)
        self.assertEqual([x['to'] for x in self.topic(data, 'register')['links']], [f'/events/{free.id}'])
        self.assertTrue(any('Квиз' in h['text'] for h in data['hints']))

    def test_full_event_is_not_offered(self):
        full = self.event('Мест нет', 100, capacity=1)
        Participation.objects.create(event=full, user=self.commander, squad=self.squad)
        self.assertEqual(self.topic(self.get(self.fighter), 'register')['links'], [])

    def test_command_topics_only_for_command(self):
        self.event('Старый сбор', -24 * 10, organizer_squad=self.squad)
        fighter, commander = self.get(self.fighter), self.get(self.commander)
        self.assertIsNone(self.topic(fighter, 'reports'))
        self.assertIsNone(self.topic(fighter, 'create'))
        self.assertIn('Просрочено отчётов: 1', self.topic(commander, 'reports')['reply'])
        self.assertIn('просрочен', commander['hints'][0]['text'])
        self.assertIsNone(self.topic(commander, 'review'))
