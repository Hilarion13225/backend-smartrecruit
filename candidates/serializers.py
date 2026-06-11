from rest_framework import serializers
from .models import CV, Experience, Formation, CompetenceCV
from jobs.serializers import CompetenceSerializer

class ExperienceSerializer(serializers.ModelSerializer):
    duree_mois = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Experience
        fields = '__all__'
        read_only_fields = ['cv']

class FormationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Formation
        fields = '__all__'
        read_only_fields = ['cv']

class CompetenceCVSerializer(serializers.ModelSerializer):
    competence_details = CompetenceSerializer(source='competence', read_only=True)
    
    class Meta:
        model = CompetenceCV
        fields = '__all__'

class CVSerializer(serializers.ModelSerializer):
    experiences = ExperienceSerializer(many=True, read_only=True)
    formations = FormationSerializer(many=True, read_only=True)
    competences_detectees = CompetenceCVSerializer(many=True, read_only=True)
    competences_ids = serializers.ListField(child=serializers.IntegerField(), write_only=True, required=False)
    
    class Meta:
        model = CV
        fields = '__all__'
        read_only_fields = ['date_creation', 'date_modification', 'candidat']
    
    def create(self, validated_data):
        competences_ids = validated_data.pop('competences_ids', [])
        cv = CV.objects.create(**validated_data)
        if competences_ids:
            for comp_id in competences_ids:
                CompetenceCV.objects.create(
                    cv=cv,
                    competence_id=comp_id,
                    niveau=3,  # Niveau par défaut
                    est_autoevalue=True
                )
        return cv