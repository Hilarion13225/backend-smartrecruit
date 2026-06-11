-- =====================================================
-- PLATEFORME DE RECRUTEMENT - BASE DE DONNÉES POSTGRESQL
-- =====================================================

-- 1. SUPPRESSION ET CRÉATION DE LA BASE
-- =====================================================

-- Terminer les connexions actives
SELECT pg_terminate_backend(pid) 
FROM pg_stat_activity 
WHERE datname = 'recruitment_db';

-- Supprimer la base si elle existe
DROP DATABASE IF EXISTS recruitment_db;

-- Créer la nouvelle base
CREATE DATABASE recruitment_db 
    ENCODING = 'UTF8'
    LC_COLLATE = 'fr_FR.UTF-8'
    LC_CTYPE = 'fr_FR.UTF-8'
    TEMPLATE = template0
    OWNER = recruit_user;

-- Se connecter à la base
\c recruitment_db;

-- =====================================================
-- 2. EXTENSIONS ET CONFIGURATIONS
-- =====================================================

-- Activer les extensions nécessaires
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";      -- Pour les UUIDs
CREATE EXTENSION IF NOT EXISTS "pg_trgm";        -- Pour la recherche textuelle
CREATE EXTENSION IF NOT EXISTS "btree_gin";      -- Pour les index avancés
CREATE EXTENSION IF NOT EXISTS "citext";         -- Pour les textes insensibles à la casse

-- Configuration des schémas
CREATE SCHEMA IF NOT EXISTS recruitment;
SET search_path TO recruitment, public;

-- =====================================================
-- 3. CRÉATION DES TABLES
-- =====================================================

-- Table: utilisateurs (héritage Django)
CREATE TABLE users_utilisateur (
    id SERIAL PRIMARY KEY,
    password VARCHAR(128) NOT NULL,
    last_login TIMESTAMP WITH TIME ZONE,
    is_superuser BOOLEAN DEFAULT FALSE,
    username VARCHAR(150) UNIQUE NOT NULL,
    first_name VARCHAR(150),
    last_name VARCHAR(150),
    email VARCHAR(254) UNIQUE NOT NULL,
    is_staff BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    date_joined TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    telephone VARCHAR(20),
    date_inscription TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    derniere_connexion TIMESTAMP WITH TIME ZONE,
    est_actif BOOLEAN DEFAULT TRUE
);

-- Table: profils utilisateurs
CREATE TABLE users_candidat (
    id SERIAL PRIMARY KEY,
    utilisateur_id INTEGER UNIQUE NOT NULL REFERENCES users_utilisateur(id) ON DELETE CASCADE,
    nom_complet VARCHAR(255) NOT NULL,
    date_naissance DATE,
    adresse TEXT,
    ville VARCHAR(100),
    pays VARCHAR(100) DEFAULT 'France',
    telephone_mobile VARCHAR(20),
    disponibilite BOOLEAN DEFAULT TRUE,
    recherche_active BOOLEAN DEFAULT TRUE,
    date_creation TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    date_modification TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE users_recruteur (
    id SERIAL PRIMARY KEY,
    utilisateur_id INTEGER UNIQUE NOT NULL REFERENCES users_utilisateur(id) ON DELETE CASCADE,
    entreprise VARCHAR(255) NOT NULL,
    poste VARCHAR(100) NOT NULL,
    telephone_pro VARCHAR(20),
    site_web_entreprise VARCHAR(200),
    verifie BOOLEAN DEFAULT FALSE,
    date_creation TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE users_admin (
    id SERIAL PRIMARY KEY,
    utilisateur_id INTEGER UNIQUE NOT NULL REFERENCES users_utilisateur(id) ON DELETE CASCADE,
    niveau_acces VARCHAR(20) DEFAULT 'MODERATEUR',
    departement VARCHAR(100),
    date_nomination TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Table: compétences
CREATE TABLE jobs_competence (
    id SERIAL PRIMARY KEY,
    nom VARCHAR(100) UNIQUE NOT NULL,
    categorie VARCHAR(50) NOT NULL,
    description TEXT,
    date_creation TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT categorie_check CHECK (categorie IN ('TECH', 'SOFT', 'LANGUE', 'CERTIF'))
);

-- Table: offres d'emploi
CREATE TABLE jobs_offre (
    id SERIAL PRIMARY KEY,
    titre VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    localisation VARCHAR(255) NOT NULL,
    type_contrat VARCHAR(50) NOT NULL,
    salaire_min DECIMAL(10,2),
    salaire_max DECIMAL(10,2),
    date_creation TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    date_expiration TIMESTAMP WITH TIME ZONE NOT NULL,
    est_active BOOLEAN DEFAULT TRUE,
    recruteur_id INTEGER NOT NULL REFERENCES users_recruteur(id) ON DELETE CASCADE,
    CONSTRAINT type_contrat_check CHECK (type_contrat IN ('CDI', 'CDD', 'INTERIM', 'STAGE', 'ALTERNANCE', 'FREELANCE')),
    CONSTRAINT salaire_check CHECK (salaire_min <= salaire_max)
);

-- Table: compétences exigées par offre (Many-to-Many)
CREATE TABLE jobs_offre_competences (
    id SERIAL PRIMARY KEY,
    offre_id INTEGER NOT NULL REFERENCES jobs_offre(id) ON DELETE CASCADE,
    competence_id INTEGER NOT NULL REFERENCES jobs_competence(id) ON DELETE CASCADE,
    UNIQUE(offre_id, competence_id)
);

-- Table: CV
CREATE TABLE candidates_cv (
    id SERIAL PRIMARY KEY,
    candidat_id INTEGER NOT NULL REFERENCES users_candidat(id) ON DELETE CASCADE,
    titre VARCHAR(200) NOT NULL,
    resume TEXT,
    fichier_pdf VARCHAR(200),
    date_creation TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    date_modification TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    est_actif BOOLEAN DEFAULT TRUE
);

-- Table: expériences professionnelles
CREATE TABLE candidates_experience (
    id SERIAL PRIMARY KEY,
    cv_id INTEGER NOT NULL REFERENCES candidates_cv(id) ON DELETE CASCADE,
    titre_poste VARCHAR(255) NOT NULL,
    entreprise VARCHAR(255) NOT NULL,
    lieu VARCHAR(255),
    date_debut DATE NOT NULL,
    date_fin DATE,
    est_emploi_actuel BOOLEAN DEFAULT FALSE,
    description TEXT NOT NULL,
    CONSTRAINT date_check CHECK (date_debut <= COALESCE(date_fin, CURRENT_DATE))
);

-- Table: formations
CREATE TABLE candidates_formation (
    id SERIAL PRIMARY KEY,
    cv_id INTEGER NOT NULL REFERENCES candidates_cv(id) ON DELETE CASCADE,
    diplome VARCHAR(255) NOT NULL,
    etablissement VARCHAR(255) NOT NULL,
    lieu VARCHAR(255),
    date_debut DATE NOT NULL,
    date_fin DATE,
    en_cours BOOLEAN DEFAULT FALSE,
    description TEXT,
    CONSTRAINT formation_date_check CHECK (date_debut <= COALESCE(date_fin, CURRENT_DATE))
);

-- Table: compétences du CV
CREATE TABLE candidates_competencecv (
    id SERIAL PRIMARY KEY,
    cv_id INTEGER NOT NULL REFERENCES candidates_cv(id) ON DELETE CASCADE,
    competence_id INTEGER NOT NULL REFERENCES jobs_competence(id) ON DELETE CASCADE,
    niveau INTEGER DEFAULT 1,
    est_autoevalue BOOLEAN DEFAULT TRUE,
    UNIQUE(cv_id, competence_id),
    CONSTRAINT niveau_check CHECK (niveau BETWEEN 1 AND 5)
);

-- Table: scores de matching
CREATE TABLE matching_score (
    id SERIAL PRIMARY KEY,
    cv_id INTEGER NOT NULL REFERENCES candidates_cv(id) ON DELETE CASCADE,
    offre_id INTEGER NOT NULL REFERENCES jobs_offre(id) ON DELETE CASCADE,
    score_global DECIMAL(5,2) NOT NULL,
    score_competences DECIMAL(5,2) NOT NULL,
    score_experience DECIMAL(5,2) NOT NULL,
    score_formation DECIMAL(5,2) NOT NULL,
    date_calcul TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    details JSONB DEFAULT '{}'::jsonb,
    UNIQUE(cv_id, offre_id),
    CONSTRAINT score_check CHECK (
        score_global BETWEEN 0 AND 100 AND
        score_competences BETWEEN 0 AND 100 AND
        score_experience BETWEEN 0 AND 100 AND
        score_formation BETWEEN 0 AND 100
    )
);

-- Table: consentement RGPD
CREATE TABLE matching_consentement (
    id SERIAL PRIMARY KEY,
    candidat_id INTEGER UNIQUE NOT NULL REFERENCES users_candidat(id) ON DELETE CASCADE,
    accepte_traitement_donnees BOOLEAN DEFAULT FALSE,
    accepte_partage_recruteurs BOOLEAN DEFAULT FALSE,
    accepte_prospection BOOLEAN DEFAULT FALSE,
    date_signature TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    date_expiration TIMESTAMP WITH TIME ZONE NOT NULL,
    version_rgpd VARCHAR(10) DEFAULT '1.0'
);

-- Table: préférences recruteur
CREATE TABLE matching_preferencesrecruteur (
    id SERIAL PRIMARY KEY,
    recruteur_id INTEGER UNIQUE NOT NULL REFERENCES users_recruteur(id) ON DELETE CASCADE,
    poids_competences DECIMAL(3,2) DEFAULT 0.4,
    poids_experience DECIMAL(3,2) DEFAULT 0.3,
    poids_formation DECIMAL(3,2) DEFAULT 0.3,
    seuil_minimum DECIMAL(5,2) DEFAULT 60,
    alertes_email BOOLEAN DEFAULT TRUE,
    tri_automatique BOOLEAN DEFAULT TRUE,
    CONSTRAINT poids_sum_check CHECK (poids_competences + poids_experience + poids_formation = 1),
    CONSTRAINT seuil_check CHECK (seuil_minimum BETWEEN 0 AND 100)
);

-- Table: actions recruteur
CREATE TABLE matching_actionrecruteur (
    id SERIAL PRIMARY KEY,
    recruteur_id INTEGER NOT NULL REFERENCES users_recruteur(id) ON DELETE CASCADE,
    score_id INTEGER NOT NULL REFERENCES matching_score(id) ON DELETE CASCADE,
    type_action VARCHAR(50) NOT NULL,
    commentaire TEXT,
    date_action TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT action_type_check CHECK (type_action IN ('VU', 'FAVORI', 'CONTACTE', 'ENTRETIEN', 'REJETE', 'EMBAUCHE'))
);

-- Table: tokens JWT (optionnel)
CREATE TABLE users_token (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users_utilisateur(id) ON DELETE CASCADE,
    token VARCHAR(500) UNIQUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL
);

-- =====================================================
-- 4. INDEXES POUR OPTIMISER LES PERFORMANCES
-- =====================================================

-- Index sur les champs fréquemment recherchés
CREATE INDEX idx_utilisateur_username ON users_utilisateur(username);
CREATE INDEX idx_utilisateur_email ON users_utilisateur(email);
CREATE INDEX idx_utilisateur_est_actif ON users_utilisateur(est_actif);

CREATE INDEX idx_candidat_recherche_active ON users_candidat(recherche_active);
CREATE INDEX idx_candidat_disponibilite ON users_candidat(disponibilite);
CREATE INDEX idx_candidat_ville ON users_candidat(ville);

CREATE INDEX idx_recruteur_entreprise ON users_recruteur(entreprise);
CREATE INDEX idx_recruteur_verifie ON users_recruteur(verifie);

CREATE INDEX idx_offre_est_active ON jobs_offre(est_active);
CREATE INDEX idx_offre_date_expiration ON jobs_offre(date_expiration);
CREATE INDEX idx_offre_type_contrat ON jobs_offre(type_contrat);
CREATE INDEX idx_offre_localisation ON jobs_offre(localisation);
CREATE INDEX idx_offre_recruteur ON jobs_offre(recruteur_id);

CREATE INDEX idx_competence_nom ON jobs_competence(nom);
CREATE INDEX idx_competence_categorie ON jobs_competence(categorie);

CREATE INDEX idx_cv_est_actif ON candidates_cv(est_actif);
CREATE INDEX idx_cv_candidat ON candidates_cv(candidat_id);
CREATE INDEX idx_cv_date_modification ON candidates_cv(date_modification);

CREATE INDEX idx_experience_cv ON candidates_experience(cv_id);
CREATE INDEX idx_experience_dates ON candidates_experience(date_debut, date_fin);

CREATE INDEX idx_formation_cv ON candidates_formation(cv_id);

CREATE INDEX idx_competencecv_cv ON candidates_competencecv(cv_id);
CREATE INDEX idx_competencecv_competence ON candidates_competencecv(competence_id);
CREATE INDEX idx_competencecv_niveau ON candidates_competencecv(niveau);

CREATE INDEX idx_score_global ON matching_score(score_global DESC);
CREATE INDEX idx_score_cv ON matching_score(cv_id);
CREATE INDEX idx_score_offre ON matching_score(offre_id);
CREATE INDEX idx_score_date_calcul ON matching_score(date_calcul DESC);

CREATE INDEX idx_action_recruteur ON matching_actionrecruteur(recruteur_id);
CREATE INDEX idx_action_score ON matching_actionrecruteur(score_id);
CREATE INDEX idx_action_date ON matching_actionrecruteur(date_action DESC);
CREATE INDEX idx_action_type ON matching_actionrecruteur(type_action);

-- Index GIN pour la recherche full-text
CREATE INDEX idx_offre_recherche_textuelle ON jobs_offre USING GIN(
    to_tsvector('french', titre || ' ' || COALESCE(description, ''))
);

CREATE INDEX idx_cv_recherche_textuelle ON candidates_cv USING GIN(
    to_tsvector('french', titre || ' ' || COALESCE(resume, ''))
);

-- Index pour les JSONB (détails des scores)
CREATE INDEX idx_score_details ON matching_score USING GIN(details);

-- Index composites pour les requêtes fréquentes
CREATE INDEX idx_offre_actif_date ON jobs_offre(est_active, date_expiration);
CREATE INDEX idx_score_global_offre ON matching_score(offre_id, score_global DESC);
CREATE INDEX idx_candidat_recherche_localisation ON users_candidat(recherche_active, ville);

-- =====================================================
-- 5. VUES (Vues SQL pour les dashboards)
-- =====================================================

-- Vue: Statistiques des candidats
CREATE OR REPLACE VIEW vue_stats_candidat AS
SELECT 
    c.id AS candidat_id,
    c.nom_complet,
    COUNT(DISTINCT cv.id) AS nombre_cvs,
    COUNT(DISTINCT exp.id) AS nombre_experiences,
    COUNT(DISTINCT form.id) AS nombre_formations,
    COUNT(DISTINCT comp.id) AS nombre_competences,
    COUNT(DISTINCT s.id) AS nombre_matchs,
    ROUND(AVG(s.score_global), 2) AS score_moyen,
    MAX(s.score_global) AS meilleur_score
FROM users_candidat c
LEFT JOIN candidates_cv cv ON cv.candidat_id = c.id AND cv.est_actif = true
LEFT JOIN candidates_experience exp ON exp.cv_id = cv.id
LEFT JOIN candidates_formation form ON form.cv_id = cv.id
LEFT JOIN candidates_competencecv comp ON comp.cv_id = cv.id
LEFT JOIN matching_score s ON s.cv_id = cv.id
GROUP BY c.id, c.nom_complet;

-- Vue: Statistiques des recruteurs
CREATE OR REPLACE VIEW vue_stats_recruteur AS
SELECT 
    r.id AS recruteur_id,
    r.entreprise,
    COUNT(DISTINCT o.id) AS total_offres,
    COUNT(DISTINCT o.id) FILTER (WHERE o.est_active = true) AS offres_actives,
    COUNT(DISTINCT s.id) AS total_candidatures,
    ROUND(AVG(s.score_global), 2) AS score_moyen_candidatures,
    COUNT(DISTINCT a.id) AS actions_effectuees
FROM users_recruteur r
LEFT JOIN jobs_offre o ON o.recruteur_id = r.id
LEFT JOIN matching_score s ON s.offre_id = o.id
LEFT JOIN matching_actionrecruteur a ON a.recruteur_id = r.id
GROUP BY r.id, r.entreprise;

-- Vue: Top offres avec meilleurs scores
CREATE OR REPLACE VIEW vue_top_offres AS
SELECT 
    o.id AS offre_id,
    o.titre,
    r.entreprise,
    COUNT(DISTINCT s.id) AS nombre_candidatures,
    ROUND(AVG(s.score_global), 2) AS score_moyen,
    MAX(s.score_global) AS meilleur_score,
    MIN(s.score_global) AS pire_score,
    COUNT(DISTINCT a.id) FILTER (WHERE a.type_action = 'ENTRETIEN') AS entretiens_programmes
FROM jobs_offre o
JOIN users_recruteur r ON r.id = o.recruteur_id
LEFT JOIN matching_score s ON s.offre_id = o.id
LEFT JOIN matching_actionrecruteur a ON a.score_id = s.id
WHERE o.est_active = true
GROUP BY o.id, o.titre, r.entreprise
ORDER BY score_moyen DESC NULLS LAST;

-- Vue: Candidats les plus prometteurs
CREATE OR REPLACE VIEW vue_top_candidats AS
SELECT 
    c.id AS candidat_id,
    c.nom_complet,
    COUNT(DISTINCT cv.id) AS nombre_cvs,
    ROUND(AVG(s.score_global), 2) AS score_moyen,
    MAX(s.score_global) AS meilleur_score,
    COUNT(DISTINCT a.id) AS nombre_actions_recruteurs,
    COUNT(DISTINCT a.id) FILTER (WHERE a.type_action = 'ENTRETIEN') AS entretiens_recus
FROM users_candidat c
JOIN candidates_cv cv ON cv.candidat_id = c.id AND cv.est_actif = true
JOIN matching_score s ON s.cv_id = cv.id
LEFT JOIN matching_actionrecruteur a ON a.score_id = s.id
GROUP BY c.id, c.nom_complet
HAVING AVG(s.score_global) > 60
ORDER BY score_moyen DESC;

-- Vue: Activité récente
CREATE OR REPLACE VIEW vue_activite_recente AS
SELECT 
    'nouvelle_offre' AS type,
    o.id AS reference_id,
    o.titre AS description,
    o.date_creation AS date,
    r.entreprise AS acteur
FROM jobs_offre o
JOIN users_recruteur r ON r.id = o.recruteur_id
WHERE o.date_creation > NOW() - INTERVAL '7 days'

UNION ALL

SELECT 
    'candidature' AS type,
    s.id AS reference_id,
    CONCAT(c.nom_complet, ' a postulé à ', o.titre) AS description,
    s.date_calcul AS date,
    o.titre AS acteur
FROM matching_score s
JOIN candidates_cv cv ON cv.id = s.cv_id
JOIN users_candidat c ON c.id = cv.candidat_id
JOIN jobs_offre o ON o.id = s.offre_id
WHERE s.date_calcul > NOW() - INTERVAL '7 days'

UNION ALL

SELECT 
    'action_recruteur' AS type,
    a.id AS reference_id,
    CONCAT('Action: ', a.type_action, ' sur ', c.nom_complet) AS description,
    a.date_action AS date,
    r.entreprise AS acteur
FROM matching_actionrecruteur a
JOIN matching_score s ON s.id = a.score_id
JOIN candidates_cv cv ON cv.id = s.cv_id
JOIN users_candidat c ON c.id = cv.candidat_id
JOIN users_recruteur r ON r.id = a.recruteur_id
WHERE a.date_action > NOW() - INTERVAL '7 days'

ORDER BY date DESC;

-- =====================================================
-- 6. FONCTIONS ET PROCÉDURES STOCKÉES
-- =====================================================

-- Fonction: Calcul automatique du score de matching
CREATE OR REPLACE FUNCTION calculer_score_matching(
    p_cv_id INTEGER,
    p_offre_id INTEGER
)
RETURNS DECIMAL AS $$
DECLARE
    v_score_competences DECIMAL;
    v_score_experience DECIMAL;
    v_score_formation DECIMAL;
    v_score_global DECIMAL;
    v_poids_comp DECIMAL;
    v_poids_exp DECIMAL;
    v_poids_form DECIMAL;
    v_details JSONB;
BEGIN
    -- Récupérer les préférences du recruteur
    SELECT 
        COALESCE(poids_competences, 0.4),
        COALESCE(poids_experience, 0.3),
        COALESCE(poids_formation, 0.3)
    INTO v_poids_comp, v_poids_exp, v_poids_form
    FROM jobs_offre o
    JOIN users_recruteur r ON r.id = o.recruteur_id
    LEFT JOIN matching_preferencesrecruteur pr ON pr.recruteur_id = r.id
    WHERE o.id = p_offre_id;
    
    -- Calculer score compétences
    WITH competences_offre AS (
        SELECT competence_id FROM jobs_offre_competences WHERE offre_id = p_offre_id
    ),
    competences_cv AS (
        SELECT competence_id, niveau FROM candidates_competencecv WHERE cv_id = p_cv_id
    )
    SELECT 
        COALESCE(AVG(
            CASE 
                WHEN cc.niveau IS NOT NULL THEN (cc.niveau::DECIMAL / 5) * 100
                ELSE 0
            END
        ), 0)
    INTO v_score_competences
    FROM competences_offre co
    LEFT JOIN competences_cv cc ON cc.competence_id = co.competence_id;
    
    -- Calculer score expérience
    SELECT 
        CASE 
            WHEN SUM(EXTRACT(YEAR FROM COALESCE(date_fin, CURRENT_DATE)) - EXTRACT(YEAR FROM date_debut)) >= 10 THEN 100
            ELSE (SUM(EXTRACT(YEAR FROM COALESCE(date_fin, CURRENT_DATE)) - EXTRACT(YEAR FROM date_debut)) / 10) * 100
        END
    INTO v_score_experience
    FROM candidates_experience
    WHERE cv_id = p_cv_id;
    
    -- Calculer score formation
    SELECT 
        CASE 
            WHEN COUNT(*) >= 3 THEN 100
            WHEN COUNT(*) = 2 THEN 70
            WHEN COUNT(*) = 1 THEN 40
            ELSE 0
        END
    INTO v_score_formation
    FROM candidates_formation
    WHERE cv_id = p_cv_id;
    
    -- Gérer les NULLs
    v_score_competences := COALESCE(v_score_competences, 0);
    v_score_experience := COALESCE(v_score_experience, 0);
    v_score_formation := COALESCE(v_score_formation, 0);
    
    -- Calculer score global pondéré
    v_score_global := 
        (v_score_competences * v_poids_comp) +
        (v_score_experience * v_poids_exp) +
        (v_score_formation * v_poids_form);
    
    -- Créer les détails JSON
    v_details := jsonb_build_object(
        'competences', v_score_competences,
        'experience', v_score_experience,
        'formation', v_score_formation,
        'poids', jsonb_build_object(
            'competences', v_poids_comp,
            'experience', v_poids_exp,
            'formation', v_poids_form
        ),
        'date_calcul', CURRENT_TIMESTAMP
    );
    
    -- Insérer ou mettre à jour le score
    INSERT INTO matching_score (
        cv_id, offre_id, score_global, score_competences,
        score_experience, score_formation, details
    ) VALUES (
        p_cv_id, p_offre_id, v_score_global, v_score_competences,
        v_score_experience, v_score_formation, v_details
    )
    ON CONFLICT (cv_id, offre_id) DO UPDATE SET
        score_global = EXCLUDED.score_global,
        score_competences = EXCLUDED.score_competences,
        score_experience = EXCLUDED.score_experience,
        score_formation = EXCLUDED.score_formation,
        details = EXCLUDED.details,
        date_calcul = CURRENT_TIMESTAMP;
    
    RETURN v_score_global;
END;
$$ LANGUAGE plpgsql;

-- Fonction: Mettre à jour la réputation du candidat
CREATE OR REPLACE FUNCTION update_candidat_reputation()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.type_action IN ('ENTRETIEN', 'EMBAUCHE') THEN
        UPDATE users_candidat 
        SET reputation = COALESCE(reputation, 0) + 
            CASE 
                WHEN NEW.type_action = 'ENTRETIEN' THEN 5
                WHEN NEW.type_action = 'EMBAUCHE' THEN 20
                ELSE 0
            END
        WHERE id = (
            SELECT candidat_id 
            FROM candidates_cv cv
            JOIN matching_score s ON s.cv_id = cv.id
            WHERE s.id = NEW.score_id
        );
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Fonction: Vérifier et désactiver les offres expirées
CREATE OR REPLACE FUNCTION desactiver_offres_expirees()
RETURNS INTEGER AS $$
DECLARE
    nb_desactivees INTEGER;
BEGIN
    UPDATE jobs_offre
    SET est_active = false
    WHERE est_active = true 
      AND date_expiration < CURRENT_TIMESTAMP;
    
    GET DIAGNOSTICS nb_desactivees = ROW_COUNT;
    RETURN nb_desactivees;
END;
$$ LANGUAGE plpgsql;

-- Fonction: Recommander des offres pour un candidat
CREATE OR REPLACE FUNCTION recommander_offres(
    p_candidat_id INTEGER,
    p_limit INTEGER DEFAULT 10
)
RETURNS TABLE(
    offre_id INTEGER,
    titre VARCHAR,
    entreprise VARCHAR,
    score_predit DECIMAL,
    raison_recommandation TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        o.id,
        o.titre,
        r.entreprise,
        -- Score prédit basé sur la correspondance des compétences
        (COUNT(DISTINCT comp_match.id)::DECIMAL / NULLIF(COUNT(DISTINCT comp_offre.id), 0) * 100) AS score_predit,
        CASE 
            WHEN COUNT(DISTINCT comp_match.id) = COUNT(DISTINCT comp_offre.id) 
                THEN 'Correspondance parfaite des compétences'
            WHEN COUNT(DISTINCT comp_match.id) > 0 
                THEN CONCAT('Correspond à ', COUNT(DISTINCT comp_match.id), ' compétences requises')
            ELSE 'Nouvelle offre similaire à vos compétences'
        END AS raison_recommandation
    FROM jobs_offre o
    JOIN users_recruteur r ON r.id = o.recruteur_id
    LEFT JOIN jobs_offre_competences comp_offre ON comp_offre.offre_id = o.id
    LEFT JOIN candidates_competencecv comp_cv ON comp_cv.competence_id = comp_offre.competence_id
    LEFT JOIN candidates_cv cv ON cv.id = comp_cv.cv_id
    LEFT JOIN jobs_offre_competences comp_match ON comp_match.offre_id = o.id 
        AND comp_match.competence_id = comp_cv.competence_id
    WHERE o.est_active = true
      AND o.date_expiration > CURRENT_TIMESTAMP
      AND cv.candidat_id = p_candidat_id
      AND cv.est_actif = true
    GROUP BY o.id, o.titre, r.entreprise
    HAVING COUNT(DISTINCT comp_match.id) > 0
    ORDER BY score_predit DESC
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- 7. TRIGGERS
-- =====================================================

-- Trigger: Mettre à jour date_modification automatiquement
CREATE OR REPLACE FUNCTION update_date_modification()
RETURNS TRIGGER AS $$
BEGIN
    NEW.date_modification = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_cv_date
    BEFORE UPDATE ON candidates_cv
    FOR EACH ROW
    EXECUTE FUNCTION update_date_modification();

CREATE TRIGGER trigger_update_candidat_date
    BEFORE UPDATE ON users_candidat
    FOR EACH ROW
    EXECUTE FUNCTION update_date_modification();

-- Trigger: Mettre à jour réputation du candidat après action
CREATE TRIGGER trigger_update_reputation
    AFTER INSERT ON matching_actionrecruteur
    FOR EACH ROW
    EXECUTE FUNCTION update_candidat_reputation();

-- Trigger: Recalculer automatiquement le score lors des modifications
CREATE OR REPLACE FUNCTION recalculer_scores_auto()
RETURNS TRIGGER AS $$
DECLARE
    v_offre RECORD;
BEGIN
    -- Si une compétence CV est modifiée
    IF TG_TABLE_NAME = 'candidates_competencecv' THEN
        FOR v_offre IN 
            SELECT DISTINCT offre_id 
            FROM jobs_offre_competences 
            WHERE competence_id = NEW.competence_id
        LOOP
            PERFORM calculer_score_matching(NEW.cv_id, v_offre.offre_id);
        END LOOP;
    END IF;
    
    -- Si une offre est modifiée
    IF TG_TABLE_NAME = 'jobs_offre_competences' THEN
        FOR v_offre IN SELECT DISTINCT cv_id FROM candidates_cv WHERE est_actif = true
        LOOP
            PERFORM calculer_score_matching(v_offre.cv_id, NEW.offre_id);
        END LOOP;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_recalculer_scores_competence
    AFTER INSERT OR UPDATE ON candidates_competencecv
    FOR EACH ROW
    EXECUTE FUNCTION recalculer_scores_auto();

-- =====================================================
-- 8. UTILISATEURS ET PERMISSIONS
-- =====================================================

-- Créer les rôles
CREATE ROLE app_admin WITH LOGIN PASSWORD 'admin_password_123';
CREATE ROLE app_recruteur WITH LOGIN PASSWORD 'recruteur_password_123';
CREATE ROLE app_candidat WITH LOGIN PASSWORD 'candidat_password_123';
CREATE ROLE app_readonly WITH LOGIN PASSWORD 'readonly_password_123';

-- Accorder les permissions
-- Admin: tous les droits
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA recruitment TO app_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA recruitment TO app_admin;

-- Recruteur: lecture/écriture sur offres, scores, actions
GRANT SELECT, INSERT, UPDATE ON jobs_offre, jobs_offre_competences, 
      matching_score, matching_actionrecruteur, matching_preferencesrecruteur TO app_recruteur;

-- Candidat: lecture/écriture sur son profil, CV, consentement
GRANT SELECT, INSERT, UPDATE ON users_candidat, candidates_cv, 
      candidates_experience, candidates_formation, candidates_competencecv,
      matching_consentement TO app_candidat;

-- Readonly: seulement lecture
GRANT SELECT ON ALL TABLES IN SCHEMA recruitment TO app_readonly;

-- =====================================================
-- 9. JOB PLANIFIÉ (Pour PostgreSQL)
-- =====================================================

-- Désactiver automatiquement les offres expirées chaque jour
CREATE OR REPLACE FUNCTION job_desactiver_offres()
RETURNS VOID AS $$
BEGIN
    PERFORM desactiver_offres_expirees();
END;
$$ LANGUAGE plpgsql;

-- Créer l'extension pg_cron pour les jobs planifiés (nécessite superuser)
-- CREATE EXTENSION IF NOT EXISTS pg_cron;

-- Planifier le job (à exécuter en tant que superuser)
-- SELECT cron.schedule('desactiver-offres', '0 0 * * *', 'SELECT job_desactiver_offres();');

-- =====================================================
-- 10. DONNÉES DE TEST (Optionnel)
-- =====================================================

-- Insertion de compétences de base
INSERT INTO jobs_competence (nom, categorie, description) VALUES
('Python', 'TECH', 'Développement en Python'),
('Django', 'TECH', 'Framework Django'),
('React', 'TECH', 'Bibliothèque React'),
('PostgreSQL', 'TECH', 'Base de données PostgreSQL'),
('Gestion de projet', 'SOFT', 'Gestion de projets agiles'),
('Communication', 'SOFT', 'Communication professionnelle'),
('Anglais', 'LANGUE', 'Anglais technique'),
('Leadership', 'SOFT', 'Management d''équipe'),
('JavaScript', 'TECH', 'Développement JavaScript'),
('Docker', 'TECH', 'Conteneurisation Docker');

-- =====================================================
-- 11. INFORMATIONS SUR LA BASE
-- =====================================================

-- Afficher les informations
\echo '=========================================='
\echo 'Base de données créée avec succès!'
\echo '=========================================='
\echo 'Tables créées:'
\dt
\echo 'Vues créées:'
\dv
\echo 'Fonctions créées:'
\df
\echo '=========================================='