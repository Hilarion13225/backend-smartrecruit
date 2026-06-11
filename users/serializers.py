from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from .models import Utilisateur, Candidat, Recruteur, Admin


# ============================================
# SERIALIZERS DE BASE
# ============================================

class UtilisateurSerializer(serializers.ModelSerializer):
    """Serializer de base pour l'utilisateur"""
    role = serializers.SerializerMethodField()
    nom_complet = serializers.SerializerMethodField()
    
    class Meta:
        model = Utilisateur
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 'nom_complet',
            'telephone', 'date_inscription', 'derniere_connexion', 
            'est_actif', 'is_staff', 'is_superuser', 'role'
        ]
        read_only_fields = ['date_inscription', 'derniere_connexion', 'est_actif']
    
    def get_role(self, obj):
        return obj.get_role()
    
    def get_nom_complet(self, obj):
        if obj.first_name or obj.last_name:
            return f"{obj.first_name} {obj.last_name}".strip()
        return obj.username


class UtilisateurDetailSerializer(serializers.ModelSerializer):
    """Serializer détaillé avec plus d'informations"""
    role = serializers.SerializerMethodField()
    profile = serializers.SerializerMethodField()
    
    class Meta:
        model = Utilisateur
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'telephone', 'date_inscription', 'derniere_connexion',
            'est_actif', 'is_staff', 'is_superuser', 'role', 'profile'
        ]
        read_only_fields = '__all__'
    
    def get_role(self, obj):
        return obj.get_role()
    
    def get_profile(self, obj):
        role = obj.get_role()
        if role == 'CANDIDAT' and hasattr(obj, 'candidat'):
            return CandidatSerializer(obj.candidat).data
        elif role == 'RECRUTEUR' and hasattr(obj, 'recruteur'):
            return RecruteurSerializer(obj.recruteur).data
        elif role == 'ADMIN' and hasattr(obj, 'admin_profile'):
            return AdminSerializer(obj.admin_profile).data
        return None


# ============================================
# SERIALIZERS POUR AUTHENTIFICATION
# ============================================

class RegisterSerializer(serializers.ModelSerializer):
    """Serializer pour l'inscription"""
    password = serializers.CharField(
        write_only=True, 
        required=True, 
        validators=[validate_password]
    )
    password2 = serializers.CharField(write_only=True, required=True)
    role = serializers.ChoiceField(
        choices=['CANDIDAT', 'RECRUTEUR'],
        write_only=True,
        required=True
    )
    
    class Meta:
        model = Utilisateur
        fields = ['username', 'email', 'password', 'password2', 'telephone', 'role']
    
    def validate(self, attrs):
        """Vérifier que les mots de passe correspondent"""
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({
                "password": "Les mots de passe ne correspondent pas"
            })
        return attrs
    
    def validate_username(self, value):
        """Vérifier que l'username n'existe pas déjà"""
        if Utilisateur.objects.filter(username=value).exists():
            raise serializers.ValidationError("Ce nom d'utilisateur est déjà pris")
        return value
    
    def validate_email(self, value):
        """Vérifier que l'email n'existe pas déjà"""
        if Utilisateur.objects.filter(email=value).exists():
            raise serializers.ValidationError("Cet email est déjà utilisé")
        return value
    
    def create(self, validated_data):
        """Créer l'utilisateur et son profil selon le rôle"""
        role = validated_data.pop('role')
        validated_data.pop('password2')
        
        # Créer l'utilisateur
        user = Utilisateur.objects.create_user(**validated_data)
        
        # Créer le profil selon le rôle
        if role == 'CANDIDAT':
            Candidat.objects.create(
                utilisateur=user,
                nom_complet=user.username
            )
        elif role == 'RECRUTEUR':
            Recruteur.objects.create(
                utilisateur=user,
                entreprise="À compléter",
                poste="À compléter"
            )
        
        return user


class LoginSerializer(serializers.Serializer):
    """Serializer pour la connexion"""
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)
    
    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')
        
        # Authentifier l'utilisateur
        user = authenticate(username=username, password=password)
        
        if not user:
            raise serializers.ValidationError(
                "Nom d'utilisateur ou mot de passe incorrect"
            )
        
        if not user.est_actif:
            raise serializers.ValidationError("Ce compte est désactivé")
        
        attrs['user'] = user
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer pour changer le mot de passe"""
    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True, validators=[validate_password])
    confirm_password = serializers.CharField(required=True, write_only=True)
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({
                "confirm_password": "Les nouveaux mots de passe ne correspondent pas"
            })
        return attrs


class ForgotPasswordSerializer(serializers.Serializer):
    """Serializer pour mot de passe oublié"""
    email = serializers.EmailField(required=True)
    
    def validate_email(self, value):
        if not Utilisateur.objects.filter(email=value).exists():
            raise serializers.ValidationError("Aucun compte associé à cet email")
        return value


class ResetPasswordSerializer(serializers.Serializer):
    """Serializer pour réinitialiser le mot de passe"""
    token = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    confirm_password = serializers.CharField(required=True)
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({
                "confirm_password": "Les mots de passe ne correspondent pas"
            })
        return attrs


# ============================================
# SERIALIZERS POUR PROFILS
# ============================================

class CandidatSerializer(serializers.ModelSerializer):
    """Serializer pour le profil candidat"""
    username = serializers.CharField(source='utilisateur.username', read_only=True)
    email = serializers.EmailField(source='utilisateur.email', read_only=True)
    telephone = serializers.CharField(source='utilisateur.telephone', read_only=True)
    date_inscription = serializers.DateTimeField(source='utilisateur.date_inscription', read_only=True)
    
    class Meta:
        model = Candidat
        fields = [
            'id', 'utilisateur', 'username', 'email', 'telephone', 'nom_complet',
            'date_naissance', 'adresse', 'ville', 'pays', 'telephone_mobile',
            'disponibilite', 'recherche_active', 'date_inscription', 'date_creation',
            'date_modification'
        ]
        read_only_fields = ['id', 'utilisateur', 'date_creation', 'date_modification']
    
    def validate_nom_complet(self, value):
        if not value or len(value.strip()) < 2:
            raise serializers.ValidationError("Le nom complet doit contenir au moins 2 caractères")
        return value.strip()


class CandidatDetailSerializer(serializers.ModelSerializer):
    """Serializer détaillé pour candidat avec statistiques"""
    utilisateur_details = UtilisateurSerializer(source='utilisateur', read_only=True)
    nombre_cvs = serializers.SerializerMethodField()
    nombre_experiences = serializers.SerializerMethodField()
    nombre_formations = serializers.SerializerMethodField()
    score_moyen = serializers.SerializerMethodField()
    
    class Meta:
        model = Candidat
        fields = [
            'id', 'utilisateur', 'utilisateur_details', 'nom_complet',
            'date_naissance', 'adresse', 'ville', 'pays', 'telephone_mobile',
            'disponibilite', 'recherche_active', 'nombre_cvs', 'nombre_experiences',
            'nombre_formations', 'score_moyen', 'date_creation', 'date_modification'
        ]
        read_only_fields = '__all__'
    
    def get_nombre_cvs(self, obj):
        return obj.cvs.filter(est_actif=True).count()
    
    def get_nombre_experiences(self, obj):
        from candidates.models import Experience
        return Experience.objects.filter(cv__candidat=obj, cv__est_actif=True).count()
    
    def get_nombre_formations(self, obj):
        from candidates.models import Formation
        return Formation.objects.filter(cv__candidat=obj, cv__est_actif=True).count()
    
    def get_score_moyen(self, obj):
        from matching.models import Score
        avg = Score.objects.filter(cv__candidat=obj, cv__est_actif=True).aggregate(
            avg=serializers.models.Avg('score_global')
        )['avg']
        return round(avg, 2) if avg else None


class RecruteurSerializer(serializers.ModelSerializer):
    """Serializer pour le profil recruteur"""
    username = serializers.CharField(source='utilisateur.username', read_only=True)
    email = serializers.EmailField(source='utilisateur.email', read_only=True)
    telephone = serializers.CharField(source='utilisateur.telephone', read_only=True)
    
    class Meta:
        model = Recruteur
        fields = [
            'id', 'utilisateur', 'username', 'email', 'telephone', 'entreprise',
            'poste', 'telephone_pro', 'site_web_entreprise', 'verifie',
            'date_creation'
        ]
        read_only_fields = ['id', 'utilisateur', 'verifie', 'date_creation']
    
    def validate_entreprise(self, value):
        if not value or len(value.strip()) < 2:
            raise serializers.ValidationError("Le nom de l'entreprise est requis")
        return value.strip()
    
    def validate_poste(self, value):
        if not value or len(value.strip()) < 2:
            raise serializers.ValidationError("Le poste est requis")
        return value.strip()


class RecruteurDetailSerializer(serializers.ModelSerializer):
    """Serializer détaillé pour recruteur avec statistiques"""
    utilisateur_details = UtilisateurSerializer(source='utilisateur', read_only=True)
    nombre_offres = serializers.SerializerMethodField()
    offres_actives = serializers.SerializerMethodField()
    total_candidatures = serializers.SerializerMethodField()
    
    class Meta:
        model = Recruteur
        fields = [
            'id', 'utilisateur', 'utilisateur_details', 'entreprise', 'poste',
            'telephone_pro', 'site_web_entreprise', 'verifie', 'nombre_offres',
            'offres_actives', 'total_candidatures', 'date_creation'
        ]
        read_only_fields = '__all__'
    
    def get_nombre_offres(self, obj):
        return obj.offres.count()
    
    def get_offres_actives(self, obj):
        return obj.offres.filter(est_active=True).count()
    
    def get_total_candidatures(self, obj):
        from matching.models import Score
        return Score.objects.filter(offre__recruteur=obj).count()


class AdminSerializer(serializers.ModelSerializer):
    """Serializer pour le profil admin"""
    username = serializers.CharField(source='utilisateur.username', read_only=True)
    email = serializers.EmailField(source='utilisateur.email', read_only=True)
    
    class Meta:
        model = Admin
        fields = [
            'id', 'utilisateur', 'username', 'email', 'niveau_acces',
            'departement', 'date_nomination'
        ]
        read_only_fields = ['id', 'utilisateur', 'date_nomination']


# ============================================
# SERIALIZERS POUR MISE À JOUR DE PROFIL
# ============================================

class UpdateProfileSerializer(serializers.Serializer):
    """Serializer pour mettre à jour le profil utilisateur"""
    # Champs communs
    email = serializers.EmailField(required=False)
    telephone = serializers.CharField(max_length=20, required=False)
    first_name = serializers.CharField(max_length=150, required=False)
    last_name = serializers.CharField(max_length=150, required=False)
    
    # Champs pour candidat
    nom_complet = serializers.CharField(max_length=255, required=False)
    date_naissance = serializers.DateField(required=False, allow_null=True)
    adresse = serializers.CharField(required=False, allow_blank=True)
    ville = serializers.CharField(max_length=100, required=False)
    pays = serializers.CharField(max_length=100, required=False)
    telephone_mobile = serializers.CharField(max_length=20, required=False)
    disponibilite = serializers.BooleanField(required=False)
    recherche_active = serializers.BooleanField(required=False)
    
    # Champs pour recruteur
    entreprise = serializers.CharField(max_length=255, required=False)
    poste = serializers.CharField(max_length=100, required=False)
    telephone_pro = serializers.CharField(max_length=20, required=False)
    site_web_entreprise = serializers.URLField(required=False, allow_blank=True)


# ============================================
# SERIALIZERS POUR ADMIN
# ============================================

class AdminUserListSerializer(serializers.ModelSerializer):
    """Serializer pour la liste des utilisateurs (admin)"""
    role = serializers.SerializerMethodField()
    est_actif_display = serializers.SerializerMethodField()
    
    class Meta:
        model = Utilisateur
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'est_actif', 'est_actif_display', 'is_staff', 'is_superuser',
            'date_joined', 'last_login', 'role'
        ]
    
    def get_role(self, obj):
        return obj.get_role()

    def get_est_actif_display(self, obj):
        return "Actif" if obj.est_actif else "Inactif"


class AdminUserCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer un utilisateur (admin)"""
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    role = serializers.ChoiceField(choices=['CANDIDAT', 'RECRUTEUR', 'ADMIN'], write_only=True)
    
    class Meta:
        model = Utilisateur
        fields = ['username', 'email', 'password', 'first_name', 'last_name', 'role', 'is_staff', 'is_superuser']
    
    def create(self, validated_data):
        role = validated_data.pop('role')
        password = validated_data.pop('password')
        
        user = Utilisateur(**validated_data)
        user.set_password(password)
        user.save()
        
        # Créer le profil selon le rôle
        if role == 'CANDIDAT':
            Candidat.objects.create(
                utilisateur=user,
                nom_complet=f"{validated_data.get('first_name', '')} {validated_data.get('last_name', '')}".strip() or user.username
            )
        elif role == 'RECRUTEUR':
            Recruteur.objects.create(
                utilisateur=user,
                entreprise="À définir",
                poste="À définir"
            )
        elif role == 'ADMIN':
            Admin.objects.create(
                utilisateur=user,
                niveau_acces='MODERATEUR'
            )
        
        return user


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    """Serializer pour mettre à jour un utilisateur (admin)"""
    role = serializers.ChoiceField(choices=['CANDIDAT', 'RECRUTEUR', 'ADMIN'], write_only=True, required=False)
    
    class Meta:
        model = Utilisateur
        fields = ['username', 'email', 'first_name', 'last_name', 'est_actif', 'is_staff', 'is_superuser', 'role']
    
    def update(self, instance, validated_data):
        role = validated_data.pop('role', None)
        
        # Mettre à jour l'utilisateur
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Changer le rôle si nécessaire
        if role and role != instance.get_role():
            # Supprimer les anciens profils
            if hasattr(instance, 'candidat'):
                instance.candidat.delete()
            if hasattr(instance, 'recruteur'):
                instance.recruteur.delete()
            if hasattr(instance, 'admin_profile'):
                instance.admin_profile.delete()
            
            # Créer le nouveau profil
            if role == 'CANDIDAT':
                Candidat.objects.create(
                    utilisateur=instance,
                    nom_complet=f"{instance.first_name} {instance.last_name}".strip() or instance.username
                )
            elif role == 'RECRUTEUR':
                Recruteur.objects.create(
                    utilisateur=instance,
                    entreprise="À définir",
                    poste="À définir"
                )
            elif role == 'ADMIN':
                Admin.objects.create(
                    utilisateur=instance,
                    niveau_acces='MODERATEUR'
                )
        
        return instance


# ============================================
# SERIALIZERS POUR STATISTIQUES ET DASHBOARD
# ============================================

class UserStatsSerializer(serializers.Serializer):
    """Serializer pour les statistiques utilisateur"""
    total_users = serializers.IntegerField()
    total_candidats = serializers.IntegerField()
    total_recruteurs = serializers.IntegerField()
    total_admins = serializers.IntegerField()
    users_actifs = serializers.IntegerField()
    users_inactifs = serializers.IntegerField()
    inscriptions_mois = serializers.IntegerField()
    inscriptions_semaine = serializers.IntegerField()


class UserActivitySerializer(serializers.Serializer):
    """Serializer pour l'activité utilisateur"""
    date = serializers.DateField()
    inscriptions = serializers.IntegerField()
    connexions = serializers.IntegerField()


class SimpleUserSerializer(serializers.ModelSerializer):
    """Serializer simple pour les relations"""
    role = serializers.SerializerMethodField()
    
    class Meta:
        model = Utilisateur
        fields = ['id', 'username', 'email', 'role']
    
    def get_role(self, obj):
        return obj.get_role()


# ============================================
# SERIALIZERS POUR NOTIFICATIONS
# ============================================

class NotificationSerializer(serializers.Serializer):
    """Serializer pour les notifications"""
    id = serializers.IntegerField()
    type = serializers.CharField()
    title = serializers.CharField()
    message = serializers.CharField()
    date = serializers.DateTimeField()
    is_read = serializers.BooleanField()
    link = serializers.URLField(required=False)
    data = serializers.JSONField(required=False)


class NotificationSettingsSerializer(serializers.Serializer):
    """Serializer pour les paramètres de notification"""
    email_notifications = serializers.BooleanField(default=True)
    push_notifications = serializers.BooleanField(default=True)
    new_match_notifications = serializers.BooleanField(default=True)
    message_notifications = serializers.BooleanField(default=True)
    offer_update_notifications = serializers.BooleanField(default=True)


# ============================================
# SERIALIZERS POUR CONSENTEMENT
# ============================================

class ConsentementSerializer(serializers.Serializer):
    """Serializer pour le consentement RGPD"""
    accepte_traitement_donnees = serializers.BooleanField(required=True)
    accepte_partage_recruteurs = serializers.BooleanField(required=True)
    accepte_prospection = serializers.BooleanField(required=True)
    version_rgpd = serializers.CharField(default="1.0")
    
    def validate(self, attrs):
        if not attrs.get('accepte_traitement_donnees'):
            raise serializers.ValidationError({
                "accepte_traitement_donnees": "Vous devez accepter le traitement de vos données"
            })
        return attrs


# ============================================
# SERIALIZERS POUR EXPORT
# ============================================

class ExportUserDataSerializer(serializers.Serializer):
    """Serializer pour l'export des données utilisateur"""
    format = serializers.ChoiceField(choices=['json', 'csv', 'pdf'], default='json')
    include_profile = serializers.BooleanField(default=True)
    include_cv = serializers.BooleanField(default=True)
    include_activities = serializers.BooleanField(default=True)