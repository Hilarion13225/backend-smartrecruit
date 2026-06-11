from django.contrib import admin

from .models import Score, ActionRecruteur, Consentement, PreferencesRecruteur


@admin.register(Score)
class ScoreAdmin(admin.ModelAdmin):
	list_display = ('id', 'cv', 'offre', 'score_global', 'date_calcul')
	search_fields = ('cv__titre', 'offre__titre')
	list_filter = ('date_calcul',)


@admin.register(ActionRecruteur)
class ActionRecruteurAdmin(admin.ModelAdmin):
	list_display = ('id', 'recruteur', 'score', 'type_action', 'date_action')
	search_fields = ('recruteur__entreprise', 'score__offre__titre')
	list_filter = ('type_action', 'date_action')


@admin.register(Consentement)
class ConsentementAdmin(admin.ModelAdmin):
	list_display = ('id', 'candidat', 'accepte_traitement_donnees', 'accepte_partage_recruteurs', 'accepte_prospection')
	list_filter = ('accepte_traitement_donnees', 'accepte_partage_recruteurs', 'accepte_prospection')


@admin.register(PreferencesRecruteur)
class PreferencesRecruteurAdmin(admin.ModelAdmin):
	list_display = ('id', 'recruteur', 'seuil_minimum', 'poids_competences', 'poids_experience', 'poids_formation')
