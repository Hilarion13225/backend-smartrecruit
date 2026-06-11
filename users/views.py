from django.shortcuts import get_object_or_404
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from django.db import models
from django.db.models import Count, Q, Avg
from django.db import transaction
from django.views.generic import TemplateView

from rest_framework import generics, status, permissions, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.pagination import PageNumberPagination
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Utilisateur, Candidat, Recruteur, Admin
from .serializers import (
    UtilisateurSerializer, 
    UtilisateurDetailSerializer,
    CandidatSerializer, 
    RecruteurSerializer, 
    AdminSerializer,
    RegisterSerializer,
    LoginSerializer,
    ChangePasswordSerializer,
    UpdateProfileSerializer,
    AdminUserListSerializer,
    AdminUserCreateSerializer,
    AdminUserUpdateSerializer
)

from jobs.models import Offre
from candidates.models import CV, Experience, Formation
from matching.models import Score, ActionRecruteur, Consentement, PreferencesRecruteur
from matching.services import MatchingService


class TestInterfaceView(TemplateView):
    template_name = 'users/test_interface.html'


# ============================================
# PAGINATION
# ============================================

class CustomPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


# ============================================
# AUTHENTIFICATION ET TOKENS
# ============================================

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Serializer personnalisé pour inclure plus d'informations dans le token"""
    
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        
        # Ajouter des informations personnalisées au token
        token['username'] = user.username
        token['email'] = user.email
        token['role'] = user.get_role()
        
        return token
    
    def validate(self, attrs):
        data = super().validate(attrs)
        
        # Ajouter des données dans la réponse
        data['user_id'] = self.user.id
        data['username'] = self.user.username
        data['email'] = self.user.email
        data['role'] = self.user.get_role()
        data['redirect_url'] = self.user.get_dashboard_url()
        data['profile_completed'] = self.user.has_completed_profile()
        
        return data


class CustomTokenObtainPairView(TokenObtainPairView):
    """Vue personnalisée pour l'obtention des tokens JWT"""
    serializer_class = CustomTokenObtainPairSerializer


class RegisterView(APIView):
    """Inscription d'un nouvel utilisateur"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            
            # Générer les tokens JWT
            refresh = RefreshToken.for_user(user)
            
            return Response({
                'success': True,
                'message': f"Inscription réussie ! Bienvenue {user.username}.",
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'role': user.get_role()
                },
                'redirect_url': user.get_dashboard_url(),
                'profile_completed': user.has_completed_profile()
            }, status=status.HTTP_201_CREATED)
        
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    """Connexion utilisateur avec JWT"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            
            # Mettre à jour la dernière connexion
            user.derniere_connexion = timezone.now()
            user.save(update_fields=['derniere_connexion'])
            
            # Générer les tokens
            refresh = RefreshToken.for_user(user)
            
            return Response({
                'success': True,
                'message': f"Bonjour {user.username} !",
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'role': user.get_role()
                },
                'redirect_url': user.get_dashboard_url(),
                'profile_completed': user.has_completed_profile()
            }, status=status.HTTP_200_OK)
        
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class LogoutView(APIView):
    """Déconnexion (blacklist du token)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            
            return Response({
                'success': True,
                'message': "Déconnexion réussie"
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


class CurrentUserView(APIView):
    """Récupérer l'utilisateur courant"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        serializer = UtilisateurSerializer(request.user)
        role = request.user.get_role()
        
        # Récupérer les détails du profil selon le rôle
        profile_data = {}
        if role == 'CANDIDAT' and hasattr(request.user, 'candidat'):
            profile_data = CandidatSerializer(request.user.candidat).data
        elif role == 'RECRUTEUR' and hasattr(request.user, 'recruteur'):
            profile_data = RecruteurSerializer(request.user.recruteur).data
        elif role == 'ADMIN' and hasattr(request.user, 'admin_profile'):
            profile_data = AdminSerializer(request.user.admin_profile).data
        
        return Response({
            **serializer.data,
            'role': role,
            'profile': profile_data,
            'dashboard_url': request.user.get_dashboard_url(),
            'profile_url': request.user.get_profile_url(),
            'profile_completed': request.user.has_completed_profile()
        })


class CurrentUserProfileView(APIView):
    """Récupérer le profil complet de l'utilisateur courant"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        role = user.get_role()
        
        data = {
            'user': UtilisateurSerializer(user).data,
            'role': role,
            'stats': {}
        }
        
        if role == 'CANDIDAT' and hasattr(user, 'candidat'):
            candidat = user.candidat
            data['profile'] = CandidatSerializer(candidat).data
            
            # Statistiques candidat
            cvs = candidat.cvs.filter(est_actif=True)
            data['stats'] = {
                'nombre_cvs': cvs.count(),
                'nombre_experiences': Experience.objects.filter(cv__in=cvs).count(),
                'nombre_formations': Formation.objects.filter(cv__in=cvs).count(),
                'nombre_matchs': Score.objects.filter(cv__in=cvs).count(),
                'score_moyen': Score.objects.filter(cv__in=cvs).aggregate(Avg('score_global'))['score_global__avg'],
                'offres_postulees': ActionRecruteur.objects.filter(score__cv__in=cvs, type_action='CONTACTE').count()
            }
            
        elif role == 'RECRUTEUR' and hasattr(user, 'recruteur'):
            recruteur = user.recruteur
            data['profile'] = RecruteurSerializer(recruteur).data
            offres = recruteur.offres.all()
            
            data['stats'] = {
                'nombre_offres': offres.count(),
                'offres_actives': offres.filter(est_active=True).count(),
                'total_candidatures': Score.objects.filter(offre__in=offres).count(),
                'candidatures_nouvelles': Score.objects.filter(
                    offre__in=offres,
                    date_calcul__gte=timezone.now() - timezone.timedelta(days=7)
                ).count(),
                'score_moyen_candidatures': Score.objects.filter(offre__in=offres).aggregate(Avg('score_global'))['score_global__avg']
            }
            
        elif role == 'ADMIN' and hasattr(user, 'admin_profile'):
            data['profile'] = AdminSerializer(user.admin_profile).data
            
            data['stats'] = {
                'total_utilisateurs': Utilisateur.objects.count(),
                'candidats': Candidat.objects.count(),
                'recruteurs': Recruteur.objects.count(),
                'offres_actives': Offre.objects.filter(est_active=True).count()
            }
        
        return Response(data)


class UpdateProfileView(APIView):
    """Mettre à jour le profil de l'utilisateur"""
    permission_classes = [IsAuthenticated]
    
    def put(self, request):
        serializer = UpdateProfileSerializer(data=request.data)
        if serializer.is_valid():
            user = request.user
            
            # Mettre à jour les champs communs
            if 'email' in serializer.validated_data:
                user.email = serializer.validated_data['email']
            if 'telephone' in serializer.validated_data:
                user.telephone = serializer.validated_data['telephone']
            user.save()
            
            # Mettre à jour le profil spécifique
            role = user.get_role()
            if role == 'CANDIDAT' and hasattr(user, 'candidat'):
                candidat = user.candidat
                candidat_serializer = CandidatSerializer(candidat, data=serializer.validated_data, partial=True)
                if candidat_serializer.is_valid():
                    candidat_serializer.save()
                    
            elif role == 'RECRUTEUR' and hasattr(user, 'recruteur'):
                recruteur = user.recruteur
                recruteur_serializer = RecruteurSerializer(recruteur, data=serializer.validated_data, partial=True)
                if recruteur_serializer.is_valid():
                    recruteur_serializer.save()
            
            return Response({
                'success': True,
                'message': 'Profil mis à jour avec succès',
                'user': UtilisateurSerializer(user).data
            })
        
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class ChangePasswordView(APIView):
    """Changer le mot de passe"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        if serializer.is_valid():
            user = request.user
            
            # Vérifier l'ancien mot de passe
            if not user.check_password(serializer.validated_data['old_password']):
                return Response({
                    'success': False,
                    'error': 'Ancien mot de passe incorrect'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Changer le mot de passe
            user.password = make_password(serializer.validated_data['new_password'])
            user.save()
            
            return Response({
                'success': True,
                'message': 'Mot de passe changé avec succès'
            })
        
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class CompleteProfileView(APIView):
    """Compléter le profil après inscription"""
    permission_classes = [IsAuthenticated]
    
    def put(self, request):
        user = request.user
        role = user.get_role()
        
        if role == 'CANDIDAT':
            if hasattr(user, 'candidat'):
                serializer = CandidatSerializer(user.candidat, data=request.data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    
                    # Vérifier si le profil est maintenant complet
                    if user.has_completed_profile():
                        return Response({
                            'success': True,
                            'message': 'Profil candidat complété',
                            'redirect_url': user.get_dashboard_url(),
                            'profile_completed': True
                        })
                    else:
                        return Response({
                            'success': True,
                            'message': 'Profil mis à jour',
                            'profile_completed': False
                        })
                return Response(serializer.errors, status=400)
                
        elif role == 'RECRUTEUR':
            if hasattr(user, 'recruteur'):
                serializer = RecruteurSerializer(user.recruteur, data=request.data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    
                    if user.has_completed_profile():
                        return Response({
                            'success': True,
                            'message': 'Profil recruteur complété',
                            'redirect_url': user.get_dashboard_url(),
                            'profile_completed': True
                        })
                    else:
                        return Response({
                            'success': True,
                            'message': 'Profil mis à jour',
                            'profile_completed': False
                        })
                return Response(serializer.errors, status=400)
        
        return Response({
            'success': False,
            'error': 'Profil non trouvé'
        }, status=404)


class ProfileStatusView(APIView):
    """Vérifier l'état de complétion du profil"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        completed = user.has_completed_profile()
        
        required_fields = []
        if user.get_role() == 'CANDIDAT' and hasattr(user, 'candidat'):
            candidat = user.candidat
            if not candidat.nom_complet:
                required_fields.append('nom_complet')
            if not user.email:
                required_fields.append('email')
                
        elif user.get_role() == 'RECRUTEUR' and hasattr(user, 'recruteur'):
            recruteur = user.recruteur
            if not recruteur.entreprise:
                required_fields.append('entreprise')
            if not recruteur.poste:
                required_fields.append('poste')
        
        return Response({
            'profile_completed': completed,
            'required_fields': required_fields,
            'redirect_url': user.get_dashboard_url() if completed else None
        })


# ============================================
# REDIRECTIONS
# ============================================

class RedirectView(APIView):
    """Redirection basée sur le rôle"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        role = user.get_role()
        
        redirect_urls = {
            'CANDIDAT': '/api/users/dashboard/candidat/',
            'RECRUTEUR': '/api/users/dashboard/recruteur/',
            'ADMIN': '/api/users/dashboard/admin/',
        }
        
        return Response({
            'role': role,
            'redirect_url': redirect_urls.get(role, '/'),
            'dashboard_url': user.get_dashboard_url()
        })


class DashboardRedirectView(APIView):
    """Redirection vers le dashboard approprié"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        return Response({
            'redirect_url': request.user.get_dashboard_url()
        })


class AdminDashboardView(APIView):
    """Dashboard pour les administrateurs"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.get_role() != 'ADMIN':
            return Response({'error': 'Accès réservé aux administrateurs'}, status=403)

        total_users = Utilisateur.objects.count()
        total_candidats = Candidat.objects.count()
        total_recruteurs = Recruteur.objects.count()
        total_admins = Admin.objects.count()

        recent_users = Utilisateur.objects.order_by('-date_inscription')[:10]

        return Response({
            'admin': AdminSerializer(request.user.admin_profile).data if hasattr(request.user, 'admin_profile') else None,
            'stats': {
                'total_utilisateurs': total_users,
                'total_candidats': total_candidats,
                'total_recruteurs': total_recruteurs,
                'total_admins': total_admins,
                'users_actifs': Utilisateur.objects.filter(est_actif=True).count(),
                'users_inactifs': Utilisateur.objects.filter(est_actif=False).count(),
                'offres_actives': Offre.objects.filter(est_active=True).count(),
            },
            'repartition_roles': {
                'candidats': total_candidats,
                'recruteurs': total_recruteurs,
                'admins': total_admins,
                'utilisateurs': max(total_users - total_candidats - total_recruteurs - total_admins, 0),
            },
            'utilisateurs_recents': UtilisateurSerializer(recent_users, many=True).data,
            'quick_actions': [
                {'name': 'Gérer les utilisateurs', 'url': '/api/users/', 'icon': 'users'},
                {'name': 'Voir les offres', 'url': '/api/jobs/offres/', 'icon': 'briefcase'},
                {'name': 'Voir les candidats', 'url': '/api/candidates/cvs/', 'icon': 'search'},
            ]
        })


# ============================================
# DASHBOARD CANDIDAT
# ============================================

class CandidatDashboardView(APIView):
    """Dashboard pour les candidats"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not hasattr(request.user, 'candidat'):
            return Response({'error': 'Accès réservé aux candidats'}, status=403)
        
        candidat = request.user.candidat
        cvs = candidat.cvs.filter(est_actif=True)
        cv_principal = cvs.first() if cvs.exists() else None
        
        stats = {
            'nombre_cvs': cvs.count(),
            'cv_principal': None,
            'offres_matchées': 0,
            'meilleurs_scores': [],
            'candidatures_envoyees': 0,
            'entretiens_recus': 0,
            'recommandations': []
        }
        
        if cv_principal:
            stats['cv_principal'] = {
                'id': cv_principal.id,
                'titre': cv_principal.titre,
                'date_modification': cv_principal.date_modification
            }
            
            # Scores de matching
            scores = Score.objects.filter(cv=cv_principal).order_by('-score_global')[:10]
            stats['offres_matchées'] = scores.count()
            stats['meilleurs_scores'] = [
                {
                    'offre': score.offre.titre,
                    'entreprise': score.offre.recruteur.entreprise,
                    'score': score.score_global,
                    'details': score.details
                }
                for score in scores
            ]
            
            # Actions des recruteurs
            stats['candidatures_envoyees'] = ActionRecruteur.objects.filter(
                score__cv=cv_principal,
                type_action='CONTACTE'
            ).count()
            
            stats['entretiens_recus'] = ActionRecruteur.objects.filter(
                score__cv=cv_principal,
                type_action='ENTRETIEN'
            ).count()
            
            # Recommandations
            stats['recommandations'] = self.get_recommandations(candidat, cv_principal)
        
        # Activités récentes
        recent_actions = ActionRecruteur.objects.filter(
            score__cv__in=cvs
        ).order_by('-date_action')[:10]
        
        activities = []
        for action in recent_actions:
            activities.append({
                'type': action.type_action,
                'offre': action.score.offre.titre,
                'entreprise': action.recruteur.entreprise,
                'date': action.date_action,
                'commentaire': action.commentaire
            })
        
        return Response({
            'candidat': {
                'id': candidat.id,
                'nom_complet': candidat.nom_complet,
                'recherche_active': candidat.recherche_active,
                'disponibilite': candidat.disponibilite
            },
            'stats': stats,
            'activites_recentes': activities,
            'quick_actions': [
                {'name': 'Créer un CV', 'url': '/api/candidates/cvs/create/', 'icon': 'plus'},
                {'name': 'Voir les offres', 'url': '/api/jobs/offres/', 'icon': 'search'},
                {'name': 'Mon profil', 'url': '/api/users/profile/candidat/', 'icon': 'user'},
                {'name': 'Mes candidatures', 'url': '/api/matching/actions/', 'icon': 'briefcase'}
            ]
        })


class CandidatProfileView(APIView):
    """Profil détaillé du candidat courant"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not hasattr(request.user, 'candidat'):
            return Response({'error': 'Accès réservé aux candidats'}, status=403)

        return Response(CandidatSerializer(request.user.candidat).data)
    
    def get_recommandations(self, candidat, cv_principal):
        """Génère des recommandations d'offres"""
        offres_recentes = Offre.objects.filter(
            est_active=True,
            date_expiration__gt=timezone.now()
        ).order_by('-date_creation')[:20]
        
        recommandations = []
        for offre in offres_recentes:
            # Vérifier si un score existe
            score = Score.objects.filter(cv=cv_principal, offre=offre).first()
            if not score:
                score = MatchingService.calculer_score_global(cv_principal, offre)
            
            if score.score_global >= 70:
                recommandations.append({
                    'offre_id': offre.id,
                    'titre': offre.titre,
                    'entreprise': offre.recruteur.entreprise,
                    'localisation': offre.localisation,
                    'score': score.score_global,
                    'type_contrat': offre.type_contrat
                })
        
        return recommandations[:5]


class CandidatStatsView(APIView):
    """Statistiques détaillées pour candidat"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not hasattr(request.user, 'candidat'):
            return Response({'error': 'Accès réservé aux candidats'}, status=403)
        
        candidat = request.user.candidat
        cvs = candidat.cvs.filter(est_actif=True)
        
        stats = {
            'global': {
                'total_cvs': cvs.count(),
                'total_experiences': Experience.objects.filter(cv__in=cvs).count(),
                'total_formations': Formation.objects.filter(cv__in=cvs).count(),
                'total_matchs': Score.objects.filter(cv__in=cvs).count()
            },
            'scores': {
                'moyen': Score.objects.filter(cv__in=cvs).aggregate(Avg('score_global'))['score_global__avg'],
                'max': Score.objects.filter(cv__in=cvs).aggregate(score_max=models.Max('score_global'))['score_max'],
                'min': Score.objects.filter(cv__in=cvs).aggregate(score_min=models.Min('score_global'))['score_min']
            },
            'offres': {
                'postulees': ActionRecruteur.objects.filter(score__cv__in=cvs, type_action='CONTACTE').count(),
                'entretiens': ActionRecruteur.objects.filter(score__cv__in=cvs, type_action='ENTRETIEN').count(),
                'rejetees': ActionRecruteur.objects.filter(score__cv__in=cvs, type_action='REJETE').count(),
                'embauches': ActionRecruteur.objects.filter(score__cv__in=cvs, type_action='EMBAUCHE').count()
            }
        }
        
        return Response(stats)


class CandidatActivitesView(APIView):
    """Activités récentes du candidat"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not hasattr(request.user, 'candidat'):
            return Response({'error': 'Accès réservé aux candidats'}, status=403)
        
        candidat = request.user.candidat
        cvs = candidat.cvs.filter(est_actif=True)
        
        # Derniers scores calculés
        derniers_scores = Score.objects.filter(
            cv__in=cvs
        ).order_by('-date_calcul')[:10]
        
        # Dernières actions des recruteurs
        dernieres_actions = ActionRecruteur.objects.filter(
            score__cv__in=cvs
        ).order_by('-date_action')[:10]
        
        return Response({
            'derniers_matchs': [
                {
                    'offre': score.offre.titre,
                    'entreprise': score.offre.recruteur.entreprise,
                    'score': score.score_global,
                    'date': score.date_calcul
                }
                for score in derniers_scores
            ],
            'dernieres_actions': [
                {
                    'type': action.type_action,
                    'offre': action.score.offre.titre,
                    'entreprise': action.recruteur.entreprise,
                    'date': action.date_action,
                    'commentaire': action.commentaire
                }
                for action in dernieres_actions
            ]
        })


class CandidatRecommandationsView(APIView):
    """Recommandations personnalisées"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not hasattr(request.user, 'candidat'):
            return Response({'error': 'Accès réservé aux candidats'}, status=403)
        
        candidat = request.user.candidat
        cvs = candidat.cvs.filter(est_actif=True)
        
        if not cvs.exists():
            return Response({'message': 'Créez d\'abord un CV'}, status=200)
        
        cv_principal = cvs.first()
        
        # Offres recommandées
        offres = Offre.objects.filter(
            est_active=True,
            date_expiration__gt=timezone.now()
        ).exclude(
            scores__cv=cv_principal
        ).order_by('-date_creation')[:20]
        
        recommandations = []
        for offre in offres:
            # Calculer le score potentiel
            score_potentiel = MatchingService.calculer_score_global(cv_principal, offre)
            
            if score_potentiel.score_global >= 65:
                recommandations.append({
                    'offre_id': offre.id,
                    'titre': offre.titre,
                    'entreprise': offre.recruteur.entreprise,
                    'localisation': offre.localisation,
                    'type_contrat': offre.type_contrat,
                    'salaire_min': offre.salaire_min,
                    'salaire_max': offre.salaire_max,
                    'score_predit': score_potentiel.score_global,
                    'competences_requises': list(offre.competences_exigees.values('id', 'nom')),
                    'date_expiration': offre.date_expiration
                })
        
        return Response({
            'recommandations': recommandations,
            'total': len(recommandations)
        })


# ============================================
# DASHBOARD RECRUTEUR
# ============================================

class RecruteurDashboardView(APIView):
    """Dashboard pour les recruteurs"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not hasattr(request.user, 'recruteur'):
            return Response({'error': 'Accès réservé aux recruteurs'}, status=403)
        
        recruteur = request.user.recruteur
        offres = recruteur.offres.all()
        
        # Statistiques globales
        stats = {
            'total_offres': offres.count(),
            'offres_actives': offres.filter(est_active=True).count(),
            'total_candidatures': Score.objects.filter(offre__in=offres).count(),
            'candidatures_nouvelles': self.get_nouvelles_candidatures(offres),
            'taux_matching_moyen': self.get_taux_matching_moyen(offres),
            'top_offres': [],
            'dernieres_candidatures': [],
            'alertes': []
        }
        
        # Top offres
        top_offres = offres.annotate(
            num_candidatures=Count('scores')
        ).order_by('-num_candidatures')[:5]
        
        stats['top_offres'] = [
            {
                'id': offre.id,
                'titre': offre.titre,
                'candidatures': offre.num_candidatures,
                'actif': offre.est_active,
                'date_expiration': offre.date_expiration
            }
            for offre in top_offres
        ]
        
        # Dernières candidatures
        stats['dernieres_candidatures'] = self.get_dernieres_candidatures(recruteur)
        
        # Alertes
        stats['alertes'] = self.get_alertes(recruteur, offres)
        
        # Préférences de matching
        preferences, _ = PreferencesRecruteur.objects.get_or_create(recruteur=recruteur)
        
        return Response({
            'recruteur': {
                'id': recruteur.id,
                'entreprise': recruteur.entreprise,
                'poste': recruteur.poste,
                'verifie': recruteur.verifie
            },
            'stats': stats,
            'preferences': {
                'seuil_minimum': preferences.seuil_minimum,
                'poids_competences': preferences.poids_competences,
                'poids_experience': preferences.poids_experience,
                'poids_formation': preferences.poids_formation
            },
            'quick_actions': [
                {'name': 'Publier une offre', 'url': '/api/jobs/offres/create/', 'icon': 'plus'},
                {'name': 'Voir les candidats', 'url': '/api/matching/match/', 'icon': 'users'},
                {'name': 'Configurer matching', 'url': '/api/users/preferences/', 'icon': 'settings'},
                {'name': 'Mes offres', 'url': '/api/jobs/offres/', 'icon': 'briefcase'}
            ]
        })


class RecruteurProfileView(APIView):
    """Profil détaillé du recruteur courant"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not hasattr(request.user, 'recruteur'):
            return Response({'error': 'Accès réservé aux recruteurs'}, status=403)

        return Response(RecruteurSerializer(request.user.recruteur).data)
    
    def get_nouvelles_candidatures(self, offres):
        """Récupère le nombre de nouvelles candidatures (7 derniers jours)"""
        last_week = timezone.now() - timezone.timedelta(days=7)
        return Score.objects.filter(
            offre__in=offres,
            date_calcul__gte=last_week
        ).count()
    
    def get_taux_matching_moyen(self, offres):
        """Calcule le taux de matching moyen"""
        avg_score = Score.objects.filter(offre__in=offres).aggregate(
            avg=Avg('score_global')
        )['avg']
        return round(avg_score, 2) if avg_score else 0
    
    def get_dernieres_candidatures(self, recruteur, limit=10):
        """Récupère les dernières candidatures"""
        scores = Score.objects.filter(
            offre__recruteur=recruteur
        ).order_by('-date_calcul')[:limit]
        
        return [
            {
                'candidat': score.cv.candidat.nom_complet,
                'offre': score.offre.titre,
                'score': score.score_global,
                'date': score.date_calcul,
                'actions_prises': ActionRecruteur.objects.filter(score=score).exists()
            }
            for score in scores
        ]
    
    def get_alertes(self, recruteur, offres):
        """Génère des alertes"""
        alertes = []
        
        # Offres qui vont expirer bientôt
        soon = timezone.now() + timezone.timedelta(days=7)
        expiring = offres.filter(date_expiration__lte=soon, est_active=True)
        
        for offre in expiring:
            jours_restants = (offre.date_expiration - timezone.now()).days
            alertes.append({
                'type': 'warning',
                'message': f"L'offre '{offre.titre}' expire dans {jours_restants} jours"
            })
        
        # Offres sans candidatures
        no_candidates = offres.annotate(
            num_scores=Count('scores')
        ).filter(num_scores=0)
        
        for offre in no_candidates:
            alertes.append({
                'type': 'info',
                'message': f"L'offre '{offre.titre}' n'a reçu aucune candidature"
            })
        
        return alertes


class RecruteurStatsView(APIView):
    """Statistiques détaillées pour recruteur"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not hasattr(request.user, 'recruteur'):
            return Response({'error': 'Accès réservé aux recruteurs'}, status=403)
        
        recruteur = request.user.recruteur
        offres = recruteur.offres.all()
        
        # Distribution des scores
        scores = Score.objects.filter(offre__in=offres)
        score_ranges = {
            'excellent': scores.filter(score_global__gte=80).count(),
            'bon': scores.filter(score_global__gte=60, score_global__lt=80).count(),
            'moyen': scores.filter(score_global__gte=40, score_global__lt=60).count(),
            'faible': scores.filter(score_global__lt=40).count()
        }
        
        # Statistiques par offre
        offres_stats = []
        for offre in offres:
            offres_stats.append({
                'id': offre.id,
                'titre': offre.titre,
                'candidatures': offre.scores.count(),
                'score_moyen': offre.scores.aggregate(Avg('score_global'))['score_global__avg'],
                'meilleur_score': offre.scores.aggregate(models.Max('score_global'))['score_global__max']
            })
        
        return Response({
            'global': {
                'total_offres': offres.count(),
                'total_candidatures': scores.count(),
                'taux_matching_moyen': scores.aggregate(Avg('score_global'))['score_global__avg'],
                'distribution_scores': score_ranges
            },
            'par_offre': offres_stats,
            'evolution': self.get_evolution_candidatures(recruteur)
        })


class UserListView(APIView):
    """Liste et création des utilisateurs pour l'administration"""
    permission_classes = [IsAuthenticated]

    def _is_admin(self, user):
        return user.get_role() == 'ADMIN'

    def get(self, request):
        if not self._is_admin(request.user):
            return Response({'error': 'Accès réservé aux administrateurs'}, status=403)

        users = Utilisateur.objects.order_by('-date_inscription')
        return Response(AdminUserListSerializer(users, many=True).data)

    def post(self, request):
        if not self._is_admin(request.user):
            return Response({'error': 'Accès réservé aux administrateurs'}, status=403)

        serializer = AdminUserCreateSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UtilisateurDetailSerializer(user).data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserDetailView(APIView):
    """Détail d'un utilisateur"""
    permission_classes = [IsAuthenticated]

    def _is_admin(self, user):
        return user.get_role() == 'ADMIN'

    def get(self, request, pk):
        if not self._is_admin(request.user):
            return Response({'error': 'Accès réservé aux administrateurs'}, status=403)

        user = get_object_or_404(Utilisateur, pk=pk)
        return Response(UtilisateurDetailSerializer(user).data)


class UserUpdateView(APIView):
    """Mise à jour d'un utilisateur"""
    permission_classes = [IsAuthenticated]

    def _is_admin(self, user):
        return user.get_role() == 'ADMIN'

    def put(self, request, pk):
        if not self._is_admin(request.user):
            return Response({'error': 'Accès réservé aux administrateurs'}, status=403)

        user = get_object_or_404(Utilisateur, pk=pk)
        serializer = AdminUserUpdateSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(UtilisateurDetailSerializer(user).data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk):
        return self.put(request, pk)


class UserDeleteView(APIView):
    """Suppression d'un utilisateur"""
    permission_classes = [IsAuthenticated]

    def _is_admin(self, user):
        return user.get_role() == 'ADMIN'

    def delete(self, request, pk):
        if not self._is_admin(request.user):
            return Response({'error': 'Accès réservé aux administrateurs'}, status=403)

        user = get_object_or_404(Utilisateur, pk=pk)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    def get_evolution_candidatures(self, recruteur):
        """Évolution des candidatures sur 30 jours"""
        evolution = []
        for i in range(30):
            date = timezone.now().date() - timezone.timedelta(days=i)
            count = Score.objects.filter(
                offre__recruteur=recruteur,
                date_calcul__date=date
            ).count()
            evolution.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })
        return evolution


class RecruteurActivitesView(APIView):
    """Activités récentes du recruteur"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not hasattr(request.user, 'recruteur'):
            return Response({'error': 'Accès réservé aux recruteurs'}, status=403)
        
        recruteur = request.user.recruteur
        
        # Dernières actions effectuées
        dernieres_actions = ActionRecruteur.objects.filter(
            recruteur=recruteur
        ).order_by('-date_action')[:20]
        
        # Nouvelles candidatures à traiter
        nouvelles_candidatures = Score.objects.filter(
            offre__recruteur=recruteur,
            date_calcul__gte=timezone.now() - timezone.timedelta(days=7)
        ).exclude(
            actions__recruteur=recruteur
        )[:20]
        
        return Response({
            'dernieres_actions': [
                {
                    'type': action.type_action,
                    'candidat': action.score.cv.candidat.nom_complet,
                    'offre': action.score.offre.titre,
                    'date': action.date_action
                }
                for action in dernieres_actions
            ],
            'nouvelles_candidatures': [
                {
                    'score_id': score.id,
                    'candidat': score.cv.candidat.nom_complet,
                    'offre': score.offre.titre,
                    'score': score.score_global,
                    'date': score.date_calcul
                }
                for score in nouvelles_candidatures
            ]
        })


class RecruteurAlertesView(APIView):
    """Alertes pour le recruteur"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not hasattr(request.user, 'recruteur'):
            return Response({'error': 'Accès réservé aux recruteurs'}, status=403)
        
        recruteur = request.user.recruteur
        offres = recruteur.offres.all()
        
        alertes = []
        
        # Offres expirant bientôt
        soon = timezone.now() + timezone.timedelta(days=7)
        expiring = offres.filter(date_expiration__lte=soon, est_active=True)
        for offre in expiring:
            jours_restants = (offre.date_expiration - timezone.now()).days
            alertes.append({
                'niveau': 'warning',
                'type': 'offre_expiration',
                'message': f"Offre '{offre.titre}' expire dans {jours_restants} jours",
                'offre_id': offre.id
            })
        
        # Offres sans candidatures
        no_candidates = offres.annotate(num_scores=Count('scores')).filter(num_scores=0)
        for offre in no_candidates:
            alertes.append({
                'niveau': 'info',
                'type': 'offre_sans_candidature',
                'message': f"L'offre '{offre.titre}' n'a reçu aucune candidature",
                'offre_id': offre.id
            })

        return Response({
            'alertes': alertes,
            'total': len(alertes)
        })