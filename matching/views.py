from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.views import APIView
from django.db.models import Q
from .models import Score, Consentement, PreferencesRecruteur, ActionRecruteur
from .serializers import ScoreSerializer, ConsentementSerializer, PreferencesRecruteurSerializer, ActionRecruteurSerializer
from .services import MatchingService
from jobs.models import Offre
from candidates.models import CV

class IsRecruteur(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and hasattr(request.user, 'recruteur')

class IsCandidat(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and hasattr(request.user, 'candidat')

class MatchOffreView(APIView):
    """Match une offre avec tous les CVs et retourne les scores"""
    permission_classes = [IsRecruteur]
    
    def get(self, request, offre_id):
        offre = generics.get_object_or_404(Offre, id=offre_id, recruteur=request.user.recruteur)
        scores = MatchingService.matcher_offre_avec_tous_cvs(offre)
        serializer = ScoreSerializer(scores, many=True)
        return Response(serializer.data)

class MatchCVView(APIView):
    """Match un CV avec toutes les offres"""
    permission_classes = [IsCandidat]
    
    def get(self, request, cv_id):
        cv = generics.get_object_or_404(CV, id=cv_id, candidat=request.user.candidat)
        offres_actives = Offre.objects.filter(est_active=True)
        scores = []
        
        for offre in offres_actives:
            score = MatchingService.calculer_score_global(cv, offre)
            if score.score_global >= 60:  # Seuil minimum par défaut
                scores.append(score)
        
        serializer = ScoreSerializer(scores, many=True)
        return Response(serializer.data)

class ActionRecruteurView(generics.ListCreateAPIView):
    """Gérer les actions du recruteur"""
    serializer_class = ActionRecruteurSerializer
    permission_classes = [IsRecruteur]
    
    def get_queryset(self):
        return ActionRecruteur.objects.filter(recruteur=self.request.user.recruteur)
    
    def perform_create(self, serializer):
        serializer.save(recruteur=self.request.user.recruteur)

class ConsentementView(generics.RetrieveUpdateAPIView):
    """Gérer le consentement RGPD du candidat"""
    serializer_class = ConsentementSerializer
    permission_classes = [IsCandidat]
    
    def get_object(self):
        return self.request.user.candidat.consentement if hasattr(self.request.user.candidat, 'consentement') else None
    
    def get(self, request, *args, **kwargs):
        consentement = self.get_object()
        if not consentement:
            return Response({'detail': 'Consentement non trouvé'}, status=404)
        serializer = self.get_serializer(consentement)
        return Response(serializer.data)
    
    def put(self, request, *args, **kwargs):
        consentement = self.get_object()
        if not consentement:
            return Response({'detail': 'Consentement non trouvé'}, status=404)
        serializer = self.get_serializer(consentement, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

class PreferencesRecruteurView(generics.RetrieveUpdateAPIView):
    """Configurer les préférences du recruteur"""
    serializer_class = PreferencesRecruteurSerializer
    permission_classes = [IsRecruteur]
    
    def get_object(self):
        prefs, created = PreferencesRecruteur.objects.get_or_create(
            recruteur=self.request.user.recruteur
        )
        return prefs

class DashboardRecruteurView(APIView):
    """Dashboard du recruteur avec statistiques"""
    permission_classes = [IsRecruteur]
    
    def get(self, request):
        recruteur = request.user.recruteur
        offres = recruteur.offres.all()
        
        stats = {
            'total_offres': offres.count(),
            'offres_actives': offres.filter(est_active=True).count(),
            'total_candidatures': Score.objects.filter(offre__in=offres).count(),
            'meilleures_candidatures': ScoreSerializer(
                Score.objects.filter(offre__in=offres).order_by('-score_global')[:10],
                many=True
            ).data,
            'actions_recentes': ActionRecruteurSerializer(
                ActionRecruteur.objects.filter(recruteur=recruteur)[:20],
                many=True
            ).data
        }
        return Response(stats)