from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator

# Create your models here.
class Utilisateur(AbstractUser):
    """Utilisateur de base avec héritage des rôles"""
    email = models.EmailField(unique=True)
    telephone = models.CharField(max_length=20, blank=True)
    date_inscription = models.DateTimeField(auto_now_add=True)
    derniere_connexion = models.DateTimeField(null=True, blank=True)
    est_actif = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
    
    def __str__(self):
        return f"{self.username} ({self.get_role()})"
    
    def get_role(self):
        if hasattr(self, 'candidat'):
            return "CANDIDAT"
        elif hasattr(self, 'recruteur'):
            return "RECRUTEUR"
        elif hasattr(self, 'admin_profile'):
            return "ADMIN"
        return "UTILISATEUR"

    def get_dashboard_url(self):
        role = self.get_role()
        if role == "CANDIDAT":
            return "/api/users/dashboard/candidat/"
        if role == "RECRUTEUR":
            return "/api/users/dashboard/recruteur/"
        if role == "ADMIN":
            return "/api/users/dashboard/admin/"
        return "/"

    def get_profile_url(self):
        role = self.get_role()
        if role == "CANDIDAT":
            return "/api/users/profile/candidat/"
        if role == "RECRUTEUR":
            return "/api/users/profile/recruteur/"
        return "/api/users/me/"

    def has_completed_profile(self):
        role = self.get_role()
        if role == "CANDIDAT" and hasattr(self, 'candidat'):
            candidat = self.candidat
            return bool(candidat.nom_complet and self.email)
        if role == "RECRUTEUR" and hasattr(self, 'recruteur'):
            recruteur = self.recruteur
            return bool(recruteur.entreprise and recruteur.poste)
        if role == "ADMIN":
            return hasattr(self, 'admin_profile')
        return False

class Candidat(models.Model):
    """Profil candidat (0-1 relation avec Utilisateur)"""
    utilisateur = models.OneToOneField(
        Utilisateur, 
        on_delete=models.CASCADE, 
        related_name='candidat'
    )
    nom_complet = models.CharField(max_length=255)
    date_naissance = models.DateField(null=True, blank=True)
    adresse = models.TextField(blank=True)
    ville = models.CharField(max_length=100, blank=True)
    pays = models.CharField(max_length=100, default="France")
    telephone_mobile = models.CharField(max_length=20, blank=True)
    disponibilite = models.BooleanField(default=True)
    recherche_active = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Candidat"
        verbose_name_plural = "Candidats"
    
    def __str__(self):
        return f"Candidat: {self.nom_complet}"
class Recruteur(models.Model):
    """Profil recruteur (0-1 relation avec Utilisateur)"""
    utilisateur = models.OneToOneField(
        Utilisateur, 
        on_delete=models.CASCADE, 
        related_name='recruteur'
    )
    entreprise = models.CharField(max_length=255)
    poste = models.CharField(max_length=100)
    telephone_pro = models.CharField(max_length=20, blank=True)
    site_web_entreprise = models.URLField(blank=True)
    verifie = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Recruteur"
        verbose_name_plural = "Recruteurs"
    
    def __str__(self):
        return f"Recruteur: {self.entreprise} - {self.poste}"
class Admin(models.Model):
    """Profil admin (0-1 relation avec Utilisateur)"""
    utilisateur = models.OneToOneField(
        Utilisateur, 
        on_delete=models.CASCADE, 
        related_name='admin_profile'
    )
    niveau_acces = models.CharField(
        max_length=20,
        choices=[
            ('SUPER', 'Super Admin'),
            ('MODERATEUR', 'Modérateur'),
            ('SUPPORT', 'Support'),
        ],
        default='MODERATEUR'
    )
    departement = models.CharField(max_length=100, blank=True)
    date_nomination = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Administrateur"
        verbose_name_plural = "Administrateurs"
    
    def __str__(self):
        return f"Admin: {self.utilisateur.username} ({self.niveau_acces})"