from django.contrib import admin

from .models import CV, Experience, Formation, CompetenceCV


@admin.register(CV)
class CVAdmin(admin.ModelAdmin):
	list_display = ('id', 'titre', 'candidat', 'est_actif', 'date_creation')
	search_fields = ('titre', 'candidat__nom_complet')
	list_filter = ('est_actif',)


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
	list_display = ('id', 'titre_poste', 'entreprise', 'cv', 'date_debut', 'date_fin')
	search_fields = ('titre_poste', 'entreprise', 'cv__titre')


@admin.register(Formation)
class FormationAdmin(admin.ModelAdmin):
	list_display = ('id', 'diplome', 'etablissement', 'cv', 'date_debut', 'date_fin')
	search_fields = ('diplome', 'etablissement', 'cv__titre')


@admin.register(CompetenceCV)
class CompetenceCVAdmin(admin.ModelAdmin):
	list_display = ('id', 'cv', 'competence', 'niveau', 'est_autoevalue')
	search_fields = ('cv__titre', 'competence__nom')
	list_filter = ('niveau', 'est_autoevalue')
