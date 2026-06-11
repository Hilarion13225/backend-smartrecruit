#!/bin/bash

# Configuration
DB_NAME="recruitment_db"
DB_USER="recruit_user"
DB_PASSWORD="${DB_PASSWORD:-recruit_password_123}"
DB_HOST="localhost"
DB_PORT="5432"
BACKUP_DIR="./backups"
DATE=$(date +%Y%m%d_%H%M%S)

# Créer le répertoire de backup
mkdir -p $BACKUP_DIR

# Fonction de sauvegarde
backup() {
    echo "📦 Sauvegarde de la base $DB_NAME..."
    
    # Sauvegarde complète avec compression
    PGPASSWORD=$DB_PASSWORD pg_dump \
        -h $DB_HOST \
        -p $DB_PORT \
        -U $DB_USER \
        -d $DB_NAME \
        -F c \
        -f "$BACKUP_DIR/backup_${DB_NAME}_$DATE.dump"
    
    # Sauvegarde en format SQL (plus lisible)
    PGPASSWORD=$DB_PASSWORD pg_dump \
        -h $DB_HOST \
        -p $DB_PORT \
        -U $DB_USER \
        -d $DB_NAME \
        -f "$BACKUP_DIR/backup_${DB_NAME}_$DATE.sql"
    
    echo "✅ Sauvegarde terminée: $BACKUP_DIR/backup_${DB_NAME}_$DATE.dump"
}

# Fonction de restauration
restore() {
    BACKUP_FILE=$1
    
    if [ -z "$BACKUP_FILE" ]; then
        echo "❌ Spécifiez un fichier de backup"
        exit 1
    fi
    
    echo "🔄 Restauration depuis $BACKUP_FILE..."
    
    # Terminer les connexions
    PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d postgres -c "
        SELECT pg_terminate_backend(pid) 
        FROM pg_stat_activity 
        WHERE datname = '$DB_NAME';
    "
    
    # Restaurer
    PGPASSWORD=$DB_PASSWORD pg_restore \
        -h $DB_HOST \
        -p $DB_PORT \
        -U $DB_USER \
        -d $DB_NAME \
        -c \
        $BACKUP_FILE
    
    echo "✅ Restauration terminée!"
}

# Fonction d'export des données
export_data() {
    echo "📤 Export des données en JSON..."
    
    # Exporter les tables principales
    for table in users_utilisateur jobs_offre candidates_cv matching_score; do
        PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME \
            -c "\copy (SELECT row_to_json(t) FROM (SELECT * FROM $table) t) TO '$BACKUP_DIR/${table}_$DATE.json'"
    done
    
    echo "✅ Export terminé!"
}

# Menu
case "$1" in
    backup)
        backup
        ;;
    restore)
        restore "$2"
        ;;
    export)
        export_data
        ;;
    *)
        echo "Usage: $0 {backup|restore backup_file|export}"
        exit 1
        ;;
esac