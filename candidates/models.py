from django.db import models
from users.models import Candidat
from jobs.models import Competence
from django.core.validators import MinValueValidator, MaxValueValidator

# Create your models here.
class CV(models.Model):
    """Curriculum Vitae (soumis par Candidat)"""
    candidat = models.ForeignKey(
        Candidat, 
        on_delete=models.CASCADE, 
        related_name='cvs'
    )
    titre = models.CharField(max_length=200)
    resume = models.TextField(blank=True)
    fichier_pdf = models.FileField(upload_to='cvs/', null=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    est_actif = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "CV"
        verbose_name_plural = "CVs"
        ordering = ['-date_creation']
    
    def __str__(self):
        return f"CV de {self.candidat.nom_complet} - {self.titre}"

class Experience(models.Model):
    """Expérience professionnelle (possédée par CV)"""
    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name='experiences')
    titre_poste = models.CharField(max_length=255)
    entreprise = models.CharField(max_length=255)
    lieu = models.CharField(max_length=255, blank=True)
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)
    est_emploi_actuel = models.BooleanField(default=False)
    description = models.TextField()
    
    class Meta:
        verbose_name = "Expérience"
        verbose_name_plural = "Expériences"
        ordering = ['-date_debut']
    
    def __str__(self):
        return f"{self.titre_poste} - {self.entreprise}"
    
    def duree_mois(self):
        """Calcule la durée en mois"""
        from dateutil.relativedelta import relativedelta
        if self.est_emploi_actuel:
            from django.utils import timezone
            fin = timezone.now().date()
        else:
            fin = self.date_fin
        diff = relativedelta(fin, self.date_debut)
        return diff.years * 12 + diff.months

class Formation(models.Model):
    """Formation (incluse dans CV)"""
    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name='formations')
    diplome = models.CharField(max_length=255)
    etablissement = models.CharField(max_length=255)
    lieu = models.CharField(max_length=255, blank=True)
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)
    en_cours = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    
    class Meta:
        verbose_name = "Formation"
        verbose_name_plural = "Formations"
        ordering = ['-date_debut']
    
    def __str__(self):
        return f"{self.diplome} - {self.etablissement}"

class CompetenceCV(models.Model):
    """Compétences détectées dans un CV (Many-to-Many with niveau)"""
    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name='competences_detectees')
    competence = models.ForeignKey(Competence, on_delete=models.CASCADE)
    niveau = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    est_autoevalue = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['cv', 'competence']
        verbose_name = "Compétence CV"
        verbose_name_plural = "Compétences CV"
    
    def __str__(self):
        return f"{self.cv.titre} - {self.competence.nom} (Niveau {self.niveau})"