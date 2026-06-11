from django.db import models
from users.models import Recruteur

# Create your models here.
class Competence(models.Model):
    """Compétence (indépendante)"""
    nom = models.CharField(max_length=100, unique=True)
    categorie = models.CharField(
        max_length=50,
        choices=[
            ('TECH', 'Technique'),
            ('SOFT', 'Soft Skill'),
            ('LANGUE', 'Langue'),
            ('CERTIF', 'Certification'),
        ],
        default='TECH'
    )
    description = models.TextField(blank=True)
    
    class Meta:
        verbose_name = "Compétence"
        verbose_name_plural = "Compétences"
        ordering = ['nom']
    
    def __str__(self):
        return self.nom

class Offre(models.Model):
    """Offre d'emploi (créée par Recruteur)"""
    titre = models.CharField(max_length=255)
    description = models.TextField()
    localisation = models.CharField(max_length=255)
    type_contrat = models.CharField(
        max_length=50,
        choices=[
            ('CDI', 'CDI'),
            ('CDD', 'CDD'),
            ('INTERIM', 'Intérim'),
            ('STAGE', 'Stage'),
            ('ALTERNANCE', 'Alternance'),
            ('FREELANCE', 'Freelance'),
        ]
    )
    salaire_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    salaire_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_expiration = models.DateTimeField()
    est_active = models.BooleanField(default=True)
    
    # Relations
    recruteur = models.ForeignKey(
        Recruteur, 
        on_delete=models.CASCADE, 
        related_name='offres'
    )
    competences_exigees = models.ManyToManyField(
        Competence, 
        related_name='offres',
        blank=True
    )
    
    class Meta:
        verbose_name = "Offre"
        verbose_name_plural = "Offres"
        ordering = ['-date_creation']
    
    def __str__(self):
        return f"{self.titre} - {self.recruteur.entreprise}"
    
    def est_valide(self):
        """Vérifie si l'offre est encore valide"""
        from django.utils import timezone
        return self.est_active and self.date_expiration > timezone.now()