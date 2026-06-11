from django.test import TestCase
from django.urls import reverse

from .models import Utilisateur, Candidat, Recruteur, Admin


class UtilisateurHelpersTest(TestCase):
	def test_candidate_helpers(self):
		user = Utilisateur.objects.create_user(
			username='candidate1',
			email='candidate1@example.com',
			password='testpass123',
		)
		Candidat.objects.create(utilisateur=user, nom_complet='Candidate One')

		self.assertEqual(user.get_role(), 'CANDIDAT')
		self.assertEqual(user.get_dashboard_url(), '/api/users/dashboard/candidat/')
		self.assertEqual(user.get_profile_url(), '/api/users/profile/candidat/')
		self.assertTrue(user.has_completed_profile())

	def test_recruiter_helpers(self):
		user = Utilisateur.objects.create_user(
			username='recruiter1',
			email='recruiter1@example.com',
			password='testpass123',
		)
		Recruteur.objects.create(utilisateur=user, entreprise='ACME', poste='HR')

		self.assertEqual(user.get_role(), 'RECRUTEUR')
		self.assertEqual(user.get_dashboard_url(), '/api/users/dashboard/recruteur/')
		self.assertEqual(user.get_profile_url(), '/api/users/profile/recruteur/')
		self.assertTrue(user.has_completed_profile())

	def test_admin_helpers(self):
		user = Utilisateur.objects.create_user(
			username='admin1',
			email='admin1@example.com',
			password='testpass123',
		)
		Admin.objects.create(utilisateur=user, niveau_acces='MODERATEUR')

		self.assertEqual(user.get_role(), 'ADMIN')
		self.assertEqual(user.get_dashboard_url(), '/api/users/dashboard/admin/')
		self.assertEqual(user.get_profile_url(), '/api/users/me/')
		self.assertTrue(user.has_completed_profile())


class UrlSmokeTest(TestCase):
	def test_users_urls_resolve(self):
		self.assertEqual(reverse('register'), '/api/users/register/')
		self.assertEqual(reverse('login'), '/api/users/login/')
		self.assertEqual(reverse('candidat-dashboard'), '/api/users/dashboard/candidat/')
		self.assertEqual(reverse('recruteur-dashboard'), '/api/users/dashboard/recruteur/')
		self.assertEqual(reverse('admin-dashboard'), '/api/users/dashboard/admin/')


class InterfaceSmokeTest(TestCase):
	def test_test_interface_loads(self):
		response = self.client.get('/')
		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'SmartRecruit')
