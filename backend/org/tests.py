from django.db import IntegrityError
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from accounts.services import generate_username, translit

from .models import HQPosition, Membership, Squad

P = Membership.Position


def make_user(username, **kw):
    return User.objects.create_user(username=username, password='x-Pass-12345', **kw)


class OrgTestBase(TestCase):
    def setUp(self):
        self.squad = Squad.objects.create(name='Ермак', direction='sso')
        self.other_squad = Squad.objects.create(name='Кубань', direction='spo')

        self.hq_head = make_user('hq', last_name='Штабов', first_name='Олег')
        HQPosition.objects.create(user=self.hq_head, role=HQPosition.Role.COMMANDER)
        self.specialist = make_user('spec', last_name='Спецов', first_name='Пётр')
        HQPosition.objects.create(user=self.specialist, role=HQPosition.Role.SPECIALIST)

        self.commander = make_user('kom', last_name='Командиров', first_name='Андрей')
        Membership.objects.create(user=self.commander, squad=self.squad, position=P.COMMANDER)
        self.fighter = make_user('boec', last_name='Бойцов', first_name='Иван', phone='+7900')
        Membership.objects.create(user=self.fighter, squad=self.squad, position=P.FIGHTER)
        self.stranger = make_user('chuzhoi', last_name='Чужой', first_name='Ник')
        Membership.objects.create(user=self.stranger, squad=self.other_squad, position=P.FIGHTER)

    def as_user(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client


class UsernameTests(TestCase):
    def test_translit(self):
        self.assertEqual(translit('Щукина Жанна'), 'shchukinazhanna')

    def test_username_unique(self):
        self.assertEqual(generate_username('Петров', 'Иван', 'Сергеевич'), 'petrov.is')
        make_user('petrov.is')
        self.assertEqual(generate_username('Петров', 'Илья', 'Семёнович'), 'petrov.is2')


class SquadTests(OrgTestBase):
    def test_anyone_can_list_squads(self):
        resp = self.as_user(self.fighter).get('/api/org/squads/')
        self.assertEqual(resp.status_code, 200)
        ermak = next(s for s in resp.data['results'] if s['name'] == 'Ермак')
        self.assertEqual(ermak['members_count'], 2)
        self.assertEqual(ermak['commander'], 'Командиров Андрей')

    def test_only_hq_leadership_creates_squads(self):
        data = {'name': 'Новый', 'direction': 'ssho'}
        self.assertEqual(self.as_user(self.commander).post('/api/org/squads/', data).status_code, 403)
        self.assertEqual(self.as_user(self.specialist).post('/api/org/squads/', data).status_code, 403)
        self.assertEqual(self.as_user(self.hq_head).post('/api/org/squads/', data).status_code, 201)

    def test_roster_hides_personal_data_from_fighters(self):
        url = f'/api/org/squads/{self.squad.id}/members/'
        public = self.as_user(self.stranger).get(url).data
        self.assertNotIn('phone', public[0])
        detail = self.as_user(self.commander).get(url).data
        self.assertIn('phone', detail[0])


class AddMemberTests(OrgTestBase):
    def url(self, squad=None):
        return f'/api/org/squads/{(squad or self.squad).id}/members/'

    def test_commander_adds_fighter_and_gets_credentials(self):
        resp = self.as_user(self.commander).post(self.url(), {
            'last_name': 'Новиков', 'first_name': 'Пётр', 'middle_name': 'Ильич',
        })
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['username'], 'novikov.pi')
        user = User.objects.get(username='novikov.pi')
        self.assertTrue(user.check_password(resp.data['password']))
        self.assertTrue(user.must_change_password)
        self.assertEqual(user.memberships.get().squad, self.squad)

    def test_commander_cannot_add_to_other_squad(self):
        resp = self.as_user(self.commander).post(self.url(self.other_squad), {
            'last_name': 'А', 'first_name': 'Б',
        })
        self.assertEqual(resp.status_code, 403)

    def test_fighter_cannot_add(self):
        resp = self.as_user(self.fighter).post(self.url(), {'last_name': 'А', 'first_name': 'Б'})
        self.assertEqual(resp.status_code, 403)

    def test_commander_cannot_appoint_command(self):
        resp = self.as_user(self.commander).post(self.url(), {
            'last_name': 'А', 'first_name': 'Б', 'position': 'commissar',
        })
        self.assertEqual(resp.status_code, 403)
        self.assertFalse(User.objects.filter(last_name='А').exists())

    def test_hq_appoints_command(self):
        resp = self.as_user(self.hq_head).post(self.url(), {
            'last_name': 'Комиссаров', 'first_name': 'Глеб', 'position': 'commissar',
        })
        self.assertEqual(resp.status_code, 201)

    def test_one_active_squad_per_user(self):
        with self.assertRaises(IntegrityError):
            Membership.objects.create(user=self.fighter, squad=self.other_squad)


class MembershipTests(OrgTestBase):
    def test_commander_promotes_candidate(self):
        cand = make_user('cand')
        m = Membership.objects.create(user=cand, squad=self.squad, position=P.CANDIDATE)
        resp = self.as_user(self.commander).patch(f'/api/org/memberships/{m.id}/', {'position': 'fighter'})
        self.assertEqual(resp.status_code, 200)
        m.refresh_from_db()
        self.assertEqual(m.position, P.FIGHTER)

    def test_commander_cannot_make_commissar(self):
        m = self.fighter.memberships.get()
        resp = self.as_user(self.commander).patch(f'/api/org/memberships/{m.id}/', {'position': 'commissar'})
        self.assertEqual(resp.status_code, 403)

    def test_exclude_keeps_history(self):
        m = self.fighter.memberships.get()
        resp = self.as_user(self.commander).delete(f'/api/org/memberships/{m.id}/')
        self.assertEqual(resp.status_code, 204)
        m.refresh_from_db()
        self.assertFalse(m.is_active)
        self.assertIsNotNone(m.left_at)

    def test_commander_cannot_remove_self(self):
        m = self.commander.memberships.get()
        resp = self.as_user(self.commander).delete(f'/api/org/memberships/{m.id}/')
        self.assertEqual(resp.status_code, 403)


class UserManagementTests(OrgTestBase):
    def test_commander_resets_own_fighter_password(self):
        resp = self.as_user(self.commander).post(f'/api/org/users/{self.fighter.id}/reset-password/')
        self.assertEqual(resp.status_code, 200)
        self.fighter.refresh_from_db()
        self.assertTrue(self.fighter.check_password(resp.data['password']))
        self.assertTrue(self.fighter.must_change_password)

    def test_commander_cannot_reset_other_squad(self):
        resp = self.as_user(self.commander).post(f'/api/org/users/{self.stranger.id}/reset-password/')
        self.assertEqual(resp.status_code, 403)

    def test_commander_cannot_reset_hq(self):
        resp = self.as_user(self.commander).post(f'/api/org/users/{self.hq_head.id}/reset-password/')
        self.assertEqual(resp.status_code, 403)

    def test_user_search_scope(self):
        names = lambda u: {r['username'] for r in self.as_user(u).get('/api/org/users/').data['results']}  # noqa: E731
        self.assertEqual(names(self.commander), {'kom', 'boec'})
        self.assertEqual(names(self.fighter), set())
        self.assertIn('chuzhoi', names(self.specialist))

    def test_only_leadership_creates_account_without_squad(self):
        data = {'last_name': 'Специалистова', 'first_name': 'Анна'}
        self.assertEqual(self.as_user(self.commander).post('/api/org/users/', data).status_code, 403)
        resp = self.as_user(self.hq_head).post('/api/org/users/', data)
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['username'], 'spetsialistova.a')

    def test_me_has_org_info(self):
        me = self.as_user(self.commander).get('/api/auth/me/').data
        self.assertEqual(me['membership']['squad_name'], 'Ермак')
        self.assertEqual(me['permissions']['commanded_squad_ids'], [self.squad.id])
        self.assertFalse(me['permissions']['is_hq_leadership'])
        self.assertTrue(self.as_user(self.hq_head).get('/api/auth/me/').data['permissions']['is_hq_leadership'])


class ProfileEditAndTransferTests(OrgTestBase):
    def test_commander_edits_profile_of_own_fighter(self):
        response = self.as_user(self.commander).patch(
            f'/api/org/users/{self.fighter.pk}/', {'phone': '+7911', 'course': 3, 'study_group': 'ПИ-21'},
            format='json')
        self.assertEqual(response.status_code, 200)
        self.fighter.refresh_from_db()
        self.assertEqual((self.fighter.phone, self.fighter.course, self.fighter.study_group),
                         ('+7911', 3, 'ПИ-21'))

    def test_commander_cannot_edit_foreign_fighter(self):
        response = self.as_user(self.commander).patch(
            f'/api/org/users/{self.stranger.pk}/', {'phone': '1'}, format='json')
        self.assertEqual(response.status_code, 404)

    def test_fighter_cannot_edit_anyone(self):
        response = self.as_user(self.fighter).patch(
            f'/api/org/users/{self.commander.pk}/', {'phone': '1'}, format='json')
        self.assertEqual(response.status_code, 404)

    def test_login_cannot_be_changed_through_profile(self):
        self.as_user(self.hq_head).patch(
            f'/api/org/users/{self.fighter.pk}/', {'username': 'hacked', 'is_superuser': True}, format='json')
        self.fighter.refresh_from_db()
        self.assertEqual(self.fighter.username, 'boec')
        self.assertFalse(self.fighter.is_superuser)

    def test_hq_transfers_fighter_and_history_is_kept(self):
        response = self.as_user(self.hq_head).post(
            f'/api/org/users/{self.fighter.pk}/transfer/', {'squad': self.other_squad.pk}, format='json')
        self.assertEqual(response.status_code, 200)
        old = Membership.objects.get(user=self.fighter, squad=self.squad)
        self.assertFalse(old.is_active)
        self.assertIsNotNone(old.left_at)
        self.assertTrue(Membership.objects.get(user=self.fighter, squad=self.other_squad).is_active)

    def test_transfer_to_same_squad_changes_only_position(self):
        self.as_user(self.hq_head).post(
            f'/api/org/users/{self.fighter.pk}/transfer/',
            {'squad': self.squad.pk, 'position': P.COMMISSAR}, format='json')
        self.assertEqual(Membership.objects.filter(user=self.fighter).count(), 1)
        self.assertEqual(Membership.objects.get(user=self.fighter).position, P.COMMISSAR)

    def test_only_hq_leadership_transfers(self):
        for user in (self.commander, self.specialist):
            response = self.as_user(user).post(
                f'/api/org/users/{self.fighter.pk}/transfer/', {'squad': self.other_squad.pk}, format='json')
            self.assertIn(response.status_code, (403, 404))
        self.assertTrue(Membership.objects.get(user=self.fighter, squad=self.squad).is_active)
