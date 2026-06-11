-- =====================================================
-- NETTOYAGE COMPLET DE LA BASE DE DONNÉES
-- =====================================================

-- Désactiver les triggers
DROP TRIGGER IF EXISTS trigger_update_cv_date ON candidates_cv CASCADE;
DROP TRIGGER IF EXISTS trigger_update_candidat_date ON users_candidat CASCADE;
DROP TRIGGER IF EXISTS trigger_update_reputation ON matching_actionrecruteur CASCADE;
DROP TRIGGER IF EXISTS trigger_recalculer_scores_competence ON candidates_competencecv CASCADE;

-- Supprimer les fonctions
DROP FUNCTION IF EXISTS calculer_score_matching(INTEGER, INTEGER) CASCADE;
DROP FUNCTION IF EXISTS update_candidat_reputation() CASCADE;
DROP FUNCTION IF EXISTS desactiver_offres_expirees() CASCADE;
DROP FUNCTION IF EXISTS recommander_offres(INTEGER, INTEGER) CASCADE;
DROP FUNCTION IF EXISTS update_date_modification() CASCADE;
DROP FUNCTION IF EXISTS recalculer_scores_auto() CASCADE;
DROP FUNCTION IF EXISTS job_desactiver_offres() CASCADE;

-- Supprimer les vues
DROP VIEW IF EXISTS vue_stats_candidat CASCADE;
DROP VIEW IF EXISTS vue_stats_recruteur CASCADE;
DROP VIEW IF EXISTS vue_top_offres CASCADE;
DROP VIEW IF EXISTS vue_top_candidats CASCADE;
DROP VIEW IF EXISTS vue_activite_recente CASCADE;

-- Supprimer les tables (ordre inverse des dépendances)
DROP TABLE IF EXISTS matching_actionrecruteur CASCADE;
DROP TABLE IF EXISTS matching_preferencesrecruteur CASCADE;
DROP TABLE IF EXISTS matching_consentement CASCADE;
DROP TABLE IF EXISTS matching_score CASCADE;
DROP TABLE IF EXISTS candidates_competencecv CASCADE;
DROP TABLE IF EXISTS candidates_formation CASCADE;
DROP TABLE IF EXISTS candidates_experience CASCADE;
DROP TABLE IF EXISTS candidates_cv CASCADE;
DROP TABLE IF EXISTS jobs_offre_competences CASCADE;
DROP TABLE IF EXISTS jobs_offre CASCADE;
DROP TABLE IF EXISTS jobs_competence CASCADE;
DROP TABLE IF EXISTS users_admin CASCADE;
DROP TABLE IF EXISTS users_recruteur CASCADE;
DROP TABLE IF EXISTS users_candidat CASCADE;
DROP TABLE IF EXISTS users_token CASCADE;
DROP TABLE IF EXISTS users_utilisateur CASCADE;

-- Supprimer les extensions
DROP EXTENSION IF EXISTS "uuid-ossp" CASCADE;
DROP EXTENSION IF EXISTS "pg_trgm" CASCADE;
DROP EXTENSION IF EXISTS "btree_gin" CASCADE;
DROP EXTENSION IF EXISTS "citext" CASCADE;

-- Supprimer le schéma
DROP SCHEMA IF EXISTS recruitment CASCADE;

-- Supprimer les rôles
DROP ROLE IF EXISTS app_admin;
DROP ROLE IF EXISTS app_recruteur;
DROP ROLE IF EXISTS app_candidat;
DROP ROLE IF EXISTS app_readonly;

\echo 'Nettoyage complet terminé!'