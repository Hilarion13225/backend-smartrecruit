from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import views

urlpatterns = [
    # Authentification
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Utilisateur courant
    path('me/', views.CurrentUserView.as_view(), name='current-user'),
    path('me/update/', views.UpdateProfileView.as_view(), name='update-profile'),
    path('me/change-password/', views.ChangePasswordView.as_view(), name='change-password'),
    
    # Redirections
    path('redirect/', views.RedirectView.as_view(), name='redirect'),
    path('complete-profile/', views.CompleteProfileView.as_view(), name='complete-profile'),
    
    # Dashboards
    path('dashboard/candidat/', views.CandidatDashboardView.as_view(), name='candidat-dashboard'),
    path('dashboard/recruteur/', views.RecruteurDashboardView.as_view(), name='recruteur-dashboard'),
    path('dashboard/admin/', views.AdminDashboardView.as_view(), name='admin-dashboard'),
    
    # Profils
    path('profile/candidat/', views.CandidatProfileView.as_view(), name='candidat-profile'),
    path('profile/recruteur/', views.RecruteurProfileView.as_view(), name='recruteur-profile'),
    
    # CRUD Utilisateurs
    path('', views.UserListView.as_view(), name='user-list'),
    path('<int:pk>/', views.UserDetailView.as_view(), name='user-detail'),
    path('<int:pk>/update/', views.UserUpdateView.as_view(), name='user-update'),
    path('<int:pk>/delete/', views.UserDeleteView.as_view(), name='user-delete'),
]