from datetime import date, timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from accounts.models import User
from events.models import Event, Participation, Sphere
from org.models import HQPosition, Membership, Squad

from . import scoring
from .models import Cosmetic, ExPatch, LaborSemester, OwnedCosmetic, PointsAdjustment

P = Membership.Position
R = Participation.Role


def make_user(username, **kw):
    return User.objects.create_user(username=username, password='x-Pass-12345', **kw)


class GameTestBase(TestCase):
    def setUp(self):
        self.sport = Sphere.objects.get(name='Спортивное')
        self.viking = Squad.objects.get(name='Викинг')
        self.pegas = Squad.objects.get(name='Пегас')
        self.hq = make_user('hq', last_name='Штабов', first_name='Олег')
        HQPosition.objects.create(user=self.hq, role=HQPosition.Role.COMMANDER)
        self.cmd = make_user('cmd', last_name='Викингов', first_name='Олаф')
        Membership.objects.create(user=self.cmd, squad=self.viking, position=P.COMMANDER)
        self.ivan = make_user('ivan', last_name='Бойцов', first_name='Иван')
        Membership.objects.create(user=self.ivan, squad=self.viking)
        self.lev = make_user('lev', last_name='Крылов', first_name='Лев')
        Membership.objects.create(user=self.lev, squad=self.pegas, position=P.CANDIDATE)

    def as_user(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def attend(self, user, role=R.PARTICIPANT, days_ago=1, sphere=None, attended=True, **event_kw):
        start = timezone.now() - timedelta(days=days_ago)
        event = Event.objects.create(
            title=event_kw.pop('title', 'Событие'), sphere=sphere or self.sport, location='КубГАУ',
            starts_at=start, ends_at=start + timedelta(hours=2), created_by=self.hq,
            status=event_kw.pop('status', Event.Status.PUBLISHED), **event_kw,
        )
        Participation.objects.create(event=event, user=user, squad=user.memberships.get().squad,
                                     role=role, attended=attended)
        return event


class ScoringTests(GameTestBase):
    def test_points_by_role_and_only_attended(self):
        self.attend(self.ivan)                      # 10
        self.attend(self.ivan, R.ORGANIZER)         # 20
        self.attend(self.ivan, R.WINNER, points_winner=50)  # 50
        self.attend(self.ivan, attended=False)      # не был - 0
        self.attend(self.ivan, status=Event.Status.CANCELLED)  # отменено - 0
        stats = scoring.user_stats([self.ivan.pk])[self.ivan.pk]
        self.assertEqual(stats.event_points, 80)
        self.assertEqual((stats.attended, stats.organized, stats.won), (3, 1, 1))

    def test_unmarking_removes_points_and_badge(self):
        event = self.attend(self.ivan)
        self.assertEqual(scoring.user_stats([self.ivan.pk])[self.ivan.pk].event_points, 10)
        Participation.objects.filter(event=event).update(attended=False)
        self.assertEqual(scoring.user_stats([self.ivan.pk])[self.ivan.pk].event_points, 0)
        self.assertEqual(self.as_user(self.ivan).get('/api/game/profile/me/').data['badges'], [])

    def test_achievement_bonus_counts_in_all_time(self):
        self.attend(self.ivan)  # «Первый шаг»: +5
        stats = scoring.user_stats([self.ivan.pk])[self.ivan.pk]
        self.assertEqual(scoring.earned(stats), 15)
        first = next(a for a, achieved, _ in stats.achievements if a.title == 'Первый шаг')
        self.assertTrue(first.bonus_points == 5)
        season = scoring.user_stats([self.ivan.pk], 'season')[self.ivan.pk]
        self.assertEqual(scoring.earned(season), 10)

    def test_season_excludes_last_year(self):
        self.attend(self.ivan, days_ago=400)
        self.assertEqual(scoring.user_stats([self.ivan.pk], 'season')[self.ivan.pk].event_points, 0)
        self.assertEqual(scoring.user_stats([self.ivan.pk])[self.ivan.pk].event_points, 10)

    def test_season_bounds(self):
        start, end = scoring.season_bounds(date(2027, 3, 1))
        self.assertEqual((start.date(), end.date()), (date(2026, 9, 1), date(2027, 9, 1)))
        self.assertEqual(scoring.season_label(date(2026, 9, 1)), '2026/2027')

    def test_levels(self):
        self.assertEqual(scoring.level_for(0)['name'], 'Новичок')
        lv = scoring.level_for(160)
        self.assertEqual((lv['name'], lv['next_name'], lv['next_min_points']), ('Активист', 'Опытный', 300))
        self.assertIsNone(scoring.level_for(5000)['next_name'])


class ProfileAndRatingTests(GameTestBase):
    def test_profile(self):
        event = self.attend(self.ivan, R.WINNER, title='Турнир')
        data = self.as_user(self.ivan).get('/api/game/profile/me/').data
        self.assertEqual(data['squad']['name'], 'Викинг')
        self.assertEqual(data['position']['value'], 'fighter')
        self.assertEqual(data['badges'][0]['event_id'], event.id)
        self.assertIsNone(data['badges'][0]['image'])  # автозначок рисует фронтенд
        self.assertEqual(data['points']['season'], 30)
        self.assertEqual(data['points']['all_time'], 45)  # 30 + «Первый шаг» 5 + «Победитель» 10
        self.assertEqual(data['points']['balance'], 45)
        self.assertEqual(data['rank']['place'], 1)

    def test_other_profile_hides_balance(self):
        data = self.as_user(self.lev).get(f'/api/game/profile/{self.ivan.pk}/').data
        self.assertIsNone(data['points']['balance'])
        self.assertIsNone(data['adjustments'])
        self.assertFalse(data['can_adjust'])

    def test_fighter_rating_includes_candidates_with_ties(self):
        self.attend(self.ivan)
        self.attend(self.lev)
        rows = self.as_user(self.ivan).get('/api/game/rating/fighters/').data['results']
        by_name = {r['full_name']: r for r in rows}
        self.assertEqual(by_name['Бойцов Иван']['rank'], 1)
        self.assertEqual(by_name['Крылов Лев']['rank'], 1)  # кандидат участвует, равные баллы
        self.assertEqual(by_name['Викингов Олаф']['rank'], 3)
        only_viking = self.as_user(self.ivan).get(f'/api/game/rating/fighters/?squad={self.viking.id}').data
        self.assertEqual({r['squad_name'] for r in only_viking['results']}, {'Викинг'})

    def test_squad_rating(self):
        self.attend(self.ivan)
        self.attend(self.cmd, R.ORGANIZER)
        PointsAdjustment.objects.create(squad=self.pegas, amount=100, comment='Всероссийский конкурс')
        rows = {r['name']: r for r in self.as_user(self.ivan).get('/api/game/rating/squads/').data['results']}
        self.assertEqual(rows['Пегас']['points'], 100)
        self.assertEqual(rows['Пегас']['rank'], 1)
        self.assertEqual((rows['Викинг']['points'], rows['Викинг']['per_member']), (30, 15.0))

    def test_bad_period(self):
        self.assertEqual(self.as_user(self.ivan).get('/api/game/rating/squads/?period=week').status_code, 400)


class AdjustmentTests(GameTestBase):
    def test_only_leadership_adjusts(self):
        body = {'user': self.ivan.pk, 'amount': 25, 'comment': 'Волонтёр месяца'}
        self.assertEqual(self.as_user(self.cmd).post('/api/game/adjustments/', body).status_code, 403)
        self.assertEqual(self.as_user(self.hq).post('/api/game/adjustments/', body).status_code, 201)
        self.assertEqual(scoring.balance(self.ivan.pk), 25)

    def test_user_xor_squad(self):
        client = self.as_user(self.hq)
        self.assertEqual(client.post('/api/game/adjustments/', {'amount': 5, 'comment': 'x'}).status_code, 400)
        self.assertEqual(client.post('/api/game/adjustments/', {
            'user': self.ivan.pk, 'squad': self.viking.pk, 'amount': 5, 'comment': 'x'}).status_code, 400)


def png_upload(name='badge.png'):
    buf = BytesIO()
    Image.new('RGB', (64, 64), 'red').save(buf, 'PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


@override_settings(MEDIA_ROOT='test-media')
class UploadTests(GameTestBase):
    def tearDown(self):
        import shutil
        shutil.rmtree('test-media', ignore_errors=True)

    def test_badge_upload(self):
        event = self.attend(self.ivan)
        resp = self.as_user(self.hq).post(f'/api/events/{event.id}/badge/', {'image': png_upload()}, format='multipart')
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertIn('/media/badges/', resp.data['badge'])
        badge = self.as_user(self.ivan).get('/api/game/profile/me/').data['badges'][0]
        self.assertIn('/media/badges/', badge['image'])
        self.assertEqual(self.as_user(self.ivan).post(
            f'/api/events/{event.id}/badge/', {'image': png_upload()}, format='multipart').status_code, 403)

    def test_not_an_image(self):
        event = self.attend(self.ivan)
        fake = SimpleUploadedFile('x.png', b'not an image', content_type='image/png')
        resp = self.as_user(self.hq).post(f'/api/events/{event.id}/badge/', {'image': fake}, format='multipart')
        self.assertEqual(resp.status_code, 400)

    def test_emblem_upload_by_commander(self):
        resp = self.as_user(self.cmd).post(f'/api/org/squads/{self.viking.id}/emblem/', {'image': png_upload()}, format='multipart')
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(self.as_user(self.cmd).post(
            f'/api/org/squads/{self.pegas.id}/emblem/', {'image': png_upload()}, format='multipart').status_code, 403)


class EventPointsTests(GameTestBase):
    def test_squad_cannot_change_points(self):
        start = (timezone.now() + timedelta(days=2)).isoformat()
        body = {'title': 'x', 'sphere': self.sport.id, 'location': 'x', 'starts_at': start, 'ends_at': start,
                'organizer_squad': self.viking.id, 'points_participant': 100}
        resp = self.as_user(self.cmd).post('/api/events/', body, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('points_participant', resp.data)
        body['points_participant'] = 10  # значение по умолчанию можно
        self.assertEqual(self.as_user(self.cmd).post('/api/events/', body, format='json').status_code, 201)
        body['points_participant'] = 100
        self.assertEqual(self.as_user(self.hq).post('/api/events/', body, format='json').status_code, 201)


class PersonalizationTests(GameTestBase):
    def setUp(self):
        super().setUp()
        PointsAdjustment.objects.create(user=self.ivan, amount=100, comment='старт')
        self.red = Cosmetic.objects.get(kind='nick_color', value='#e03131')       # 40
        self.gold = Cosmetic.objects.get(kind='frame', value='gold')              # 200, с 600 баллов
        self.slots = Cosmetic.objects.get(kind='badge_slots', value='3')         # 100

    def client_ivan(self):
        return self.as_user(self.ivan)

    def test_buy_equips_and_spends_without_touching_rating(self):
        resp = self.client_ivan().post(f'/api/game/looks/{self.red.id}/buy/')
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['balance'], 60)
        self.assertEqual(resp.data['look']['nick_color'], '#e03131')
        rows = self.client_ivan().get('/api/game/rating/fighters/?period=all').data['results']
        me = next(r for r in rows if r['user_id'] == self.ivan.pk)
        self.assertEqual((me['points'], me['nick']['nick_color']), (100, '#e03131'))
        self.assertEqual(self.client_ivan().post(f'/api/game/looks/{self.red.id}/buy/').status_code, 400)

    def test_level_lock(self):
        self.assertEqual(self.client_ivan().post(f'/api/game/looks/{self.gold.id}/buy/').status_code, 403)
        PointsAdjustment.objects.create(user=self.ivan, amount=600, comment='много')
        self.assertEqual(self.client_ivan().post(f'/api/game/looks/{self.gold.id}/buy/').status_code, 201)

    def test_not_enough_points(self):
        legend = Cosmetic.objects.get(kind='title', value='Легенда Штаба')  # 300, с 1000
        PointsAdjustment.objects.create(user=self.ivan, amount=1000, comment='x')
        OwnedCosmetic.objects.create(user=self.ivan, cosmetic=self.gold, price=900)
        self.assertEqual(self.client_ivan().post(f'/api/game/looks/{legend.id}/buy/').status_code, 400)

    def test_equip_free_and_unequip(self):
        free = Cosmetic.objects.get(kind='jacket_color', value='#c8935f')
        sand = Cosmetic.objects.get(kind='jacket_color', value='#d6b47c')
        client = self.client_ivan()
        self.assertEqual(client.post(f'/api/game/looks/{sand.id}/equip/').status_code, 403)  # не куплено
        client.post(f'/api/game/looks/{sand.id}/buy/')
        self.assertEqual(client.get('/api/game/looks/').data['look']['jacket_color'], '#d6b47c')
        self.assertEqual(client.post(f'/api/game/looks/{free.id}/equip/').data['look']['jacket_color'], '#c8935f')
        resp = client.post('/api/game/looks/unequip/jacket_color/')
        self.assertEqual(resp.data['look']['jacket_color'], '#c8935f')  # по умолчанию целинка
        self.assertEqual(client.post('/api/game/looks/unequip/badge_slots/').status_code, 400)

    def test_worn_badges_and_slots(self):
        events = [self.attend(self.ivan, title=f'E{i}', days_ago=10 - i) for i in range(8)]
        client = self.client_ivan()
        state = client.get('/api/game/looks/').data
        self.assertEqual(state['badge_slots'], 6)
        self.assertEqual(state['worn_badge_ids'], [e.id for e in events[::-1][:6]])  # последние
        ids = [e.id for e in events[:7]]
        self.assertEqual(client.post('/api/game/looks/badges/', {'event_ids': ids}, format='json').status_code, 400)
        client.post(f'/api/game/looks/{self.slots.id}/buy/')
        resp = client.post('/api/game/looks/badges/', {'event_ids': ids}, format='json')
        self.assertEqual(resp.data['worn_badge_ids'], ids)
        other = self.attend(self.lev)
        resp = client.post('/api/game/looks/badges/', {'event_ids': [other.id]}, format='json')
        self.assertEqual(resp.status_code, 400)


class EasterEggTests(GameTestBase):
    def setUp(self):
        super().setUp()
        self.crown = Cosmetic.objects.get(kind='prefix', admin_only=True)
        self.admin = make_user('root', last_name='Админов', first_name='Админ')
        self.admin.is_superuser = True
        self.admin.save()

    def test_visible_but_locked_for_everyone_else(self):
        PointsAdjustment.objects.create(user=self.ivan, amount=1000, comment='x')
        catalog = self.as_user(self.ivan).get('/api/game/looks/').data['catalog']
        egg = next(c for c in catalog if c['id'] == self.crown.id)
        self.assertEqual((egg['admin_only'], egg['owned'], egg['available']), (True, False, False))
        self.assertEqual(self.as_user(self.ivan).post(f'/api/game/looks/{self.crown.id}/buy/').status_code, 403)
        self.assertEqual(self.as_user(self.ivan).post(f'/api/game/looks/{self.crown.id}/equip/').status_code, 403)

    def test_admin_owns_and_wears(self):
        resp = self.as_user(self.admin).post(f'/api/game/looks/{self.crown.id}/equip/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['look']['prefix'], '👑')
        self.assertEqual(resp.data['balance'], 0)  # бесплатно


class DirectionHeadTests(GameTestBase):
    def test_direction_head_patch(self):
        resp = self.as_user(self.hq).post('/api/org/hq-positions/', {
            'user': self.cmd.pk, 'role': 'direction_head', 'direction': 'Аграрное', 'rso_direction': 'seo',
        })
        self.assertEqual(resp.status_code, 201, resp.data)
        patches = self.as_user(self.cmd).get('/api/game/profile/me/').data['insignia']['position_patches']
        self.assertEqual(patches[0], {'level': 'hq', 'role': 'direction_head', 'direction': 'seo',
                                      'label': 'Руководитель направления СЭО'})

    def test_direction_required(self):
        resp = self.as_user(self.hq).post('/api/org/hq-positions/', {'user': self.cmd.pk, 'role': 'direction_head'})
        self.assertEqual(resp.status_code, 400)


class SemesterTests(GameTestBase):
    def body(self, **kw):
        data = {'squad': self.viking.id, 'year': 2026, 'location': 'Динская', 'employer': 'Агро'}
        data.update(kw)
        return data

    def test_commander_records_semester_and_fighters_get_brick(self):
        resp = self.as_user(self.cmd).post('/api/game/semesters/', self.body(), format='json')
        self.assertEqual(resp.status_code, 201, resp.data)
        sid = resp.data['id']
        resp = self.as_user(self.cmd).patch(f'/api/game/semesters/{sid}/',
                                            {'participants': [self.ivan.pk, self.cmd.pk]}, format='json')
        self.assertEqual(resp.status_code, 200, resp.data)
        insignia = self.as_user(self.ivan).get('/api/game/profile/me/').data['insignia']
        self.assertEqual(insignia['bricks'], [2026])
        self.assertEqual(insignia['semester_patches'][0]['location'], 'Динская')

    def test_only_own_squad_members(self):
        sid = self.as_user(self.cmd).post('/api/game/semesters/', self.body(), format='json').data['id']
        resp = self.as_user(self.cmd).patch(f'/api/game/semesters/{sid}/', {'participants': [self.lev.pk]}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_permissions_and_uniqueness(self):
        self.assertEqual(self.as_user(self.ivan).post('/api/game/semesters/', self.body(), format='json').status_code, 403)
        self.assertEqual(self.as_user(self.cmd).post(
            '/api/game/semesters/', self.body(squad=self.pegas.id), format='json').status_code, 403)
        self.as_user(self.hq).post('/api/game/semesters/', self.body(), format='json')
        self.assertEqual(self.as_user(self.cmd).post('/api/game/semesters/', self.body(), format='json').status_code, 400)

    def test_one_brick_per_year(self):
        s1 = LaborSemester.objects.create(squad=self.viking, year=2025, location='a')
        s2 = LaborSemester.objects.create(squad=self.pegas, year=2025, location='b')
        s1.participants.add(self.ivan)
        s2.participants.add(self.ivan)
        insignia = self.as_user(self.ivan).get('/api/game/profile/me/').data['insignia']
        self.assertEqual(insignia['bricks'], [2025])
        self.assertEqual(len(insignia['semester_patches']), 2)


class ExPatchTests(GameTestBase):
    def test_candidates_and_award(self):
        old = Membership.objects.get(user=self.cmd)
        old.is_active = False
        old.save()
        data = self.as_user(self.hq).get(f'/api/game/profile/{self.cmd.pk}/').data
        self.assertEqual(data['ex_candidates'][0]['kind'], 'commander')
        body = {'user': self.cmd.pk, 'kind': 'commander', 'level': 'squad', 'year_from': 2024, 'year_to': 2025}
        self.assertEqual(self.as_user(self.cmd).post('/api/game/ex-patches/', body).status_code, 403)
        self.assertEqual(self.as_user(self.hq).post('/api/game/ex-patches/', body).status_code, 201)
        self.assertEqual(self.as_user(self.hq).post('/api/game/ex-patches/', body).status_code, 400)  # одна такого типа
        data = self.as_user(self.hq).get(f'/api/game/profile/{self.cmd.pk}/').data
        self.assertEqual(data['ex_candidates'], [])
        self.assertEqual(data['insignia']['ex_patches'][0]['kind_display'], 'Экс-командир')
        pid = ExPatch.objects.get().id
        self.assertEqual(self.as_user(self.hq).delete(f'/api/game/ex-patches/{pid}/').status_code, 204)

    def test_bad_period(self):
        body = {'user': self.cmd.pk, 'kind': 'commissar', 'level': 'squad', 'year_from': 2025, 'year_to': 2024}
        self.assertEqual(self.as_user(self.hq).post('/api/game/ex-patches/', body).status_code, 400)


class InsigniaTests(GameTestBase):
    def test_position_patches(self):
        fighter = self.as_user(self.ivan).get('/api/game/profile/me/').data['insignia']
        self.assertEqual(fighter['position_patches'],
                         [{'level': 'squad', 'role': 'fighter', 'direction': 'ssho', 'label': 'Боец'}])
        candidate = self.as_user(self.lev).get('/api/game/profile/me/').data['insignia']
        self.assertEqual(candidate['position_patches'], [])
        HQPosition.objects.create(user=self.cmd, role=HQPosition.Role.SPECIALIST)
        both = self.as_user(self.cmd).get('/api/game/profile/me/').data['insignia']['position_patches']
        self.assertEqual([(p['level'], p['role']) for p in both], [('hq', 'staff'), ('squad', 'commander')])

    def test_chevrons_and_default_look(self):
        data = self.as_user(self.ivan).get('/api/game/profile/me/').data
        self.assertEqual(set(data['insignia']['chevrons']), {'rso', 'region', 'hq'})
        self.assertIsNone(data['insignia']['chevrons']['hq']['image'])
        self.assertEqual(data['look']['jacket_color'], '#c8935f')
