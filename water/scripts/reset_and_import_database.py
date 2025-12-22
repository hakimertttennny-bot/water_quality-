#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script pour réinitialiser et importer le fichier SQL dans le conteneur MySQL Docker
"""
import subprocess
import sys
import io
from pathlib import Path

# Configurer l'encodage UTF-8 pour stdout sur Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def check_docker_container():
    """Vérifier si le conteneur MySQL est en cours d'exécution"""
    try:
        result = subprocess.run(
            ['docker', 'ps', '--filter', 'name=water_quality_mysql', '--format', '{{.Names}}'],
            capture_output=True,
            text=True,
            check=True
        )
        return 'water_quality_mysql' in result.stdout
    except subprocess.CalledProcessError:
        return False

def reset_and_import_sql():
    """Supprimer les tables existantes et importer le fichier SQL"""
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    sql_file = project_root / 'water_quality_db.sql'
    
    if not sql_file.exists():
        print(f"Erreur: Le fichier {sql_file} n'existe pas!")
        return False
    
    if not check_docker_container():
        print("Erreur: Le conteneur MySQL 'water_quality_mysql' n'est pas en cours d'exécution!")
        print("Veuillez démarrer le conteneur avec: docker-compose up -d mysql")
        return False
    
    print("Reinitialisation de la base de donnees...")
    
    try:
        # Supprimer complètement la base de données et la recréer
        print("Suppression de la base de donnees existante...")
        drop_db_sql = "DROP DATABASE IF EXISTS water_quality_db; CREATE DATABASE water_quality_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        drop_result = subprocess.run(
            ['docker', 'exec', '-i', 'water_quality_mysql', 'mysql', '-uroot', '-prootpassword'],
            input=drop_db_sql,
            capture_output=True,
            text=True,
            check=True
        )
        print("[OK] Base de donnees recreee avec succes")
        
        # Lire et exécuter le fichier SQL
        print(f"Importation du fichier SQL: {sql_file}")
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # Remplacer la collation pour mieux gérer les caractères spéciaux
        sql_content = sql_content.replace('utf8mb4_general_ci', 'utf8mb4_unicode_ci')
        
        # Remplacer INSERT INTO par INSERT IGNORE INTO pour éviter les erreurs de doublons
        sql_content = sql_content.replace('INSERT INTO `', 'INSERT IGNORE INTO `')
        
        # Supprimer les ALTER TABLE qui ajoutent des contraintes UNIQUE (déjà dans CREATE TABLE)
        # Ces lignes peuvent causer des erreurs si les données existent déjà
        import re
        # Supprimer les lignes ALTER TABLE qui ajoutent UNIQUE KEY
        sql_content = re.sub(r"ALTER TABLE `\w+`\s+ADD UNIQUE KEY[^;]+;", "", sql_content, flags=re.MULTILINE)
        
        # Exécuter le fichier SQL avec gestion d'erreurs
        import_result = subprocess.run(
            ['docker', 'exec', '-i', 'water_quality_mysql', 'mysql', '-uroot', '-prootpassword', '--default-character-set=utf8mb4', 'water_quality_db'],
            input=sql_content,
            capture_output=True,
            text=True,
            check=False  # Ne pas échouer immédiatement pour voir les erreurs
        )
        
        if import_result.returncode != 0:
            # Afficher les erreurs mais continuer si ce sont juste des avertissements
            if 'ERROR' in import_result.stderr and 'Duplicate entry' not in import_result.stderr:
                print(f"Erreurs lors de l'importation: {import_result.stderr}")
                return False
            elif 'Duplicate entry' in import_result.stderr:
                print("Avertissement: Certaines entrees existent deja (ignorees grace a INSERT IGNORE)")
            else:
                print(f"Avertissements: {import_result.stderr}")
        
        print("[OK] Base de donnees importee avec succes!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"Erreur lors de l'importation: {e}")
        if e.stderr:
            print(f"Erreur: {e.stderr}")
        if e.stdout:
            print(f"Sortie: {e.stdout}")
        return False
    except Exception as e:
        print(f"Erreur inattendue: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = reset_and_import_sql()
    sys.exit(0 if success else 1)

