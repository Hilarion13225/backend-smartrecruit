from rest_framework import serializers
from .models import Competence, Offre
from users.serializers import RecruteurSerializer

class CompetenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Competence
        fields = '__all__'

class OffreSerializer(serializers.ModelSerializer):
    recruteur_details = RecruteurSerializer(source='recruteur', read_only=True)
    competences_exigees_details = CompetenceSerializer(source='competences_exigees', many=True, read_only=True)
    competences_ids = serializers.ListField(child=serializers.IntegerField(), write_only=True, required=False)
    est_valide = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Offre
        fields = '__all__'
        read_only_fields = ['date_creation', 'recruteur']
    
    def create(self, validated_data):
        competences_ids = validated_data.pop('competences_ids', [])
        offre = Offre.objects.create(**validated_data)
        if competences_ids:
            competences = Competence.objects.filter(id__in=competences_ids)
            offre.competences_exigees.set(competences)
        return offre