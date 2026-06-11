#!/bin/bash

echo "🐘 Installation de la base de données PostgreSQL"

# Variables
DB_NAME="recruitment_db"
DB_USER="recruit_user"
DB_PASSWORD="recruit_password_123"

# 1. Vérifier PostgreSQL
if ! command -v psql &> /dev/null; then
    echo "❌ PostgreSQL n'est pas installé"
    echo "Installation: sudo apt install postgresql postgresql-contrib"
    exit 1
fi

# 2. Démarrer PostgreSQL
sudo service postgresql start

# 3. Créer l'utilisateur et la base
sudo -u postgres psql <<EOF
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '$DB_USER') THEN
        CREATE USER $DB_USER WITH PASSWORD '$DB_PASSWORD';
    END IF;
END
$$;

-- Créer la base de données
DROP DATABASE IF EXISTS $DB_NAME;
CREATE DATABASE $DB_NAME OWNER $DB_USER;

-- Accorder les privilèges
GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $DB_USER;

-- Configurer les extensions
\c $DB_NAME
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
EOF

# 4. Exécuter le script SQL principal
PGPASSWORD=$DB_PASSWORD psql -h localhost -U $DB_USER -d $DB_NAME -f database/setup_postgresql.sql

# 5. Vérifier l'installation
echo -e "\n📊 Vérification de l'installation..."
PGPASSWORD=$DB_PASSWORD psql -h localhost -U $DB_USER -d $DB_NAME -c "\dt" | grep -E "users_|jobs_|candidates_|matching_"

echo -e "\n✅ Installation terminée!"
echo "Base de données: $DB_NAME"
echo "Utilisateur: $DB_USER"
echo "Mot de passe: $DB_PASSWORD"