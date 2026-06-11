from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from users.models import Candidat, Recruteur
from jobs.models import Offre, Competence
from candidates.models import CV

# Create your models here.
class Score(models.Model):
    """Score de matching entre CV et Offre (produit par CV+Offre)"""
    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name='scores')
    offre = models.ForeignKey(Offre, on_delete=models.CASCADE, related_name='scores')
    score_global = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    score_competences = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    score_experience = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    score_formation = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    date_calcul = models.DateTimeField(auto_now_add=True)
    details = models.JSONField(default=dict)  # Stocke les détails du calcul
    
    class Meta:
        verbose_name = "Score"
        verbose_name_plural = "Scores"
        unique_together = ['cv', 'offre']
        ordering = ['-score_global']
    
    def __str__(self):
        return f"Score {self.score_global}% - {self.cv.titre} / {self.offre.titre}"

class Consentement(models.Model):
    """Consentement RGPD du candidat (donné par Candidat)"""
    candidat = models.OneToOneField(
        Candidat, 
        on_delete=models.CASCADE, 
        related_name='consentement'
    )
    accepte_traitement_donnees = models.BooleanField(default=False)
    accepte_partage_recruteurs = models.BooleanField(default=False)
    accepte_prospection = models.BooleanField(default=False)
    date_signature = models.DateTimeField(auto_now_add=True)
    date_expiration = models.DateTimeField()
    version_rgpd = models.CharField(max_length=10, default="1.0")
    
    def __str__(self):
        return f"Consentement de {self.candidat.nom_complet}"
    
    def est_valide(self):
        from django.utils import timezone
        return self.accepte_traitement_donnees and self.date_expiration > timezone.now()

class PreferencesRecruteur(models.Model):
    """Préférences de matching du recruteur (configuré par Recruteur)"""
    recruteur = models.OneToOneField(
        Recruteur, 
        on_delete=models.CASCADE, 
        related_name='preferences'
    )
    poids_competences = models.FloatField(default=0.4, validators=[MinValueValidator(0), MaxValueValidator(1)])
    poids_experience = models.FloatField(default=0.3, validators=[MinValueValidator(0), MaxValueValidator(1)])
    poids_formation = models.FloatField(default=0.3, validators=[MinValueValidator(0), MaxValueValidator(1)])
    seuil_minimum = models.FloatField(default=60, validators=[MinValueValidator(0), MaxValueValidator(100)])
    alertes_email = models.BooleanField(default=True)
    tri_automatique = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "Préférences Recruteur"
        verbose_name_plural = "Préférences Recruteurs"
    
    def __str__(self):
        return f"Préférences de {self.recruteur.utilisateur.username}"
    
    def save(self, *args, **kwargs):
        # S'assurer que la somme des poids = 1
        total = self.poids_competences + self.poids_experience + self.poids_formation
        if abs(total - 1.0) > 0.01:
            raise ValueError("La somme des poids doit être égale à 1")
        super().save(*args, **kwargs)

class ActionRecruteur(models.Model):
    """Actions effectuées par le recruteur sur les candidatures"""
    recruteur = models.ForeignKey(Recruteur, on_delete=models.CASCADE, related_name='actions')
    score = models.ForeignKey(Score, on_delete=models.CASCADE, related_name='actions')
    type_action = models.CharField(
        max_length=50,
        choices=[
            ('VU', 'Vu'),
            ('FAVORI', 'Ajouté aux favoris'),
            ('CONTACTE', 'Contacté'),
            ('ENTRETIEN', 'Programmé entretien'),
            ('REJETE', 'Rejeté'),
            ('EMBAUCHE', 'Embauché'),
        ]
    )
    commentaire = models.TextField(blank=True)
    date_action = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Action Recruteur"
        verbose_name_plural = "Actions Recruteurs"
        ordering = ['-date_action']
    
    def __str__(self):
        return f"{self.recruteur.entreprise} - {self.type_action} - {self.score.cv.titre}"