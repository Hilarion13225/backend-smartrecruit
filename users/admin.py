from django.contrib import admin

from .models import Utilisateur, Candidat, Recruteur, Admin


@admin.register(Utilisateur)
class UtilisateurAdmin(admin.ModelAdmin):
	list_display = ('id', 'username', 'email', 'est_actif', 'is_staff', 'is_superuser')
	search_fields = ('username', 'email')
	list_filter = ('est_actif', 'is_staff', 'is_superuser')


@admin.register(Candidat)
class CandidatAdmin(admin.ModelAdmin):
	list_display = ('id', 'nom_complet', 'utilisateur', 'ville', 'pays', 'disponibilite', 'recherche_active')
	search_fields = ('nom_complet', 'utilisateur__username', 'utilisateur__email')
	list_filter = ('disponibilite', 'recherche_active', 'pays')


@admin.register(Recruteur)
class RecruteurAdmin(admin.ModelAdmin):
	list_display = ('id', 'entreprise', 'poste', 'utilisateur', 'verifie')
	search_fields = ('entreprise', 'poste', 'utilisateur__username', 'utilisateur__email')
	list_filter = ('verifie',)


@admin.register(Admin)
class AdminProfileAdmin(admin.ModelAdmin):
	list_display = ('id', 'utilisateur', 'niveau_acces', 'departement')
	search_fields = ('utilisateur__username', 'utilisateur__email', 'departement')
	list_filter = ('niveau_acces',)
