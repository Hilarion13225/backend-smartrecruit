from typing import Dict, List, Tuple
from django.db.models import Q, Count
from jobs.models import Offre, Competence
from candidates.models import CV, CompetenceCV, Experience, Formation
from .models import Score, PreferencesRecruteur

class MatchingService:
    """Service de calcul de matching entre CV et Offres"""
    
    @staticmethod
    def calculer_score_competences(cv: CV, offre: Offre, preferences) -> Tuple[float, Dict]:
        """Calcule le score de matching des compétences"""
        competences_offre = set(offre.competences_exigees.values_list('id', flat=True))
        
        if not competences_offre:
            return 100.0, {'message': 'Aucune compétence exigée'}
        
        competences_cv = CompetenceCV.objects.filter(
            cv=cv, 
            competence_id__in=competences_offre
        ).select_related('competence')
        
        if not competences_cv:
            return 0.0, {'competences_trouvees': [], 'competences_manquantes': list(competences_offre)}
        
        # Calcul du score pondéré par niveaux
        score_total = 0
        details = {
            'competences_trouvees': [],
            'competences_manquantes': [],
            'details_par_competence': {}
        }
        
        for comp_id in competences_offre:
            cv_comp = next((cc for cc in competences_cv if cc.competence_id == comp_id), None)
            if cv_comp:
                niveau_score = (cv_comp.niveau / 5.0) * 100
                score_total += niveau_score
                details['competences_trouvees'].append({
                    'id': comp_id,
                    'nom': cv_comp.competence.nom,
                    'niveau': cv_comp.niveau,
                    'score': niveau_score
                })
            else:
                details['competences_manquantes'].append(comp_id)
                score_total += 0
        
        score_moyen = score_total / len(competences_offre)
        return score_moyen, details
    
    @staticmethod
    def calculer_score_experience(cv: CV, offre: Offre, preferences) -> Tuple[float, Dict]:
        """Calcule le score basé sur l'expérience"""
        experiences = cv.experiences.all()
        if not experiences:
            return 0.0, {'message': 'Aucune expérience', 'total_annees': 0}
        
        # Calculer les années d'expérience totales
        total_mois = sum(exp.duree_mois() for exp in experiences)
        total_annees = total_mois / 12.0
        
        # Score basé sur une échelle logarithmique (plus d'expérience = mieux jusqu'à 10 ans)
        score = min(100.0, (total_annees / 10.0) * 100)
        
        details = {
            'total_annees': total_annees,
            'nombre_experiences': len(experiences),
            'derniere_experience': str(experiences.first()) if experiences else None
        }
        
        return score, details
    
    @staticmethod
    def calculer_score_formation(cv: CV, offre: Offre, preferences) -> Tuple[float, Dict]:
        """Calcule le score basé sur la formation"""
        formations = cv.formations.all()
        if not formations:
            return 0.0, {'message': 'Aucune formation'}
        
        # Système de points basé sur le niveau de diplôme (à personnaliser)
        niveau_diplomes = {
            'BAC': 20,
            'BTS': 40,
            'LICENCE': 60,
            'MASTER': 80,
            'DOCTORAT': 100,
        }
        
        score_max = 0
        for formation in formations:
            for key, value in niveau_diplomes.items():
                if key in formation.diplome.upper():
                    score_max = max(score_max, value)
                    break
        
        details = {
            'plus_haut_diplome': score_max,
            'nombre_formations': len(formations),
            'formations': [f.diplome for f in formations[:5]]
        }
        
        return float(score_max), details
    
    @staticmethod
    def calculer_score_global(cv: CV, offre: Offre) -> Score:
        """Calcule le score global et crée l'objet Score"""
        # Récupérer les préférences du recruteur
        try:
            preferences = offre.recruteur.preferences
        except PreferencesRecruteur.DoesNotExist:
            # Préférences par défaut
            preferences = PreferencesRecruteur(
                poids_competences=0.4,
                poids_experience=0.3,
                poids_formation=0.3
            )
        
        # Calculer chaque composante
        score_comp, details_comp = MatchingService.calculer_score_competences(cv, offre, preferences)
        score_exp, details_exp = MatchingService.calculer_score_experience(cv, offre, preferences)
        score_form, details_form = MatchingService.calculer_score_formation(cv, offre, preferences)
        
        # Calculer le score global pondéré
        score_global = (
            score_comp * preferences.poids_competences +
            score_exp * preferences.poids_experience +
            score_form * preferences.poids_formation
        )
        
        # Créer ou mettre à jour le score
        score, created = Score.objects.update_or_create(
            cv=cv,
            offre=offre,
            defaults={
                'score_global': round(score_global, 2),
                'score_competences': round(score_comp, 2),
                'score_experience': round(score_exp, 2),
                'score_formation': round(score_form, 2),
                'details': {
                    'competences': details_comp,
                    'experience': details_exp,
                    'formation': details_form,
                    'poids_utilises': {
                        'competences': preferences.poids_competences,
                        'experience': preferences.poids_experience,
                        'formation': preferences.poids_formation
                    }
                }
            }
        )
        
        return score
    
    @staticmethod
    def matcher_offre_avec_tous_cvs(offre: Offre, seuil_minimum: float = None):
        """Match une offre avec tous les CVs disponibles"""
        if seuil_minimum is None:
            try:
                seuil_minimum = offre.recruteur.preferences.seuil_minimum
            except:
                seuil_minimum = 60.0
        
        cvs = CV.objects.filter(candidat__recherche_active=True, est_actif=True)
        scores = []
        
        for cv in cvs:
            # Vérifier le consentement
            if hasattr(cv.candidat, 'consentement'):
                if not cv.candidat.consentement.est_valide():
                    continue
            
            score = MatchingService.calculer_score_global(cv, offre)
            if score.score_global >= seuil_minimum:
                scores.append(score)
        
        # Trier par score global
        scores.sort(key=lambda x: x.score_global, reverse=True)
        return scores