from rest_framework import serializers
from .models import Score, Consentement, PreferencesRecruteur, ActionRecruteur
from jobs.serializers import OffreSerializer
from candidates.serializers import CVSerializer

class ScoreSerializer(serializers.ModelSerializer):
    cv_details = CVSerializer(source='cv', read_only=True)
    offre_details = OffreSerializer(source='offre', read_only=True)
    
    class Meta:
        model = Score
        fields = '__all__'
        read_only_fields = ['date_calcul', 'details']

class ConsentementSerializer(serializers.ModelSerializer):
    est_valide = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Consentement
        fields = '__all__'
        read_only_fields = ['date_signature', 'candidat']

class PreferencesRecruteurSerializer(serializers.ModelSerializer):
    class Meta:
        model = PreferencesRecruteur
        fields = '__all__'
        read_only_fields = ['recruteur']

class ActionRecruteurSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActionRecruteur
        fields = '__all__'
        read_only_fields = ['date_action', 'recruteur']