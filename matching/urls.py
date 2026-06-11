from django.urls import path
from . import views

urlpatterns = [
    path('match/offre/<int:offre_id>/', views.MatchOffreView.as_view(), name='match-offre'),
    path('match/cv/<int:cv_id>/', views.MatchCVView.as_view(), name='match-cv'),
    path('actions/', views.ActionRecruteurView.as_view(), name='actions'),
    path('consentement/', views.ConsentementView.as_view(), name='consentement'),
    path('preferences/', views.PreferencesRecruteurView.as_view(), name='preferences'),
    path('dashboard/recruteur/', views.DashboardRecruteurView.as_view(), name='dashboard-recruteur'),
]