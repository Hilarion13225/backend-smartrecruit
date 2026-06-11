from django.contrib import admin

from .models import Competence, Offre


@admin.register(Competence)
class CompetenceAdmin(admin.ModelAdmin):
	list_display = ('id', 'nom', 'categorie')
	search_fields = ('nom', 'categorie')
	list_filter = ('categorie',)


@admin.register(Offre)
class OffreAdmin(admin.ModelAdmin):
	list_display = ('id', 'titre', 'localisation', 'type_contrat', 'est_active', 'date_expiration')
	search_fields = ('titre', 'localisation', 'recruteur__entreprise')
	list_filter = ('type_contrat', 'est_active')
