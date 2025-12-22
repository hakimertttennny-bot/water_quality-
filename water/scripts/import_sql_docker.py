#!/usr/bin/env python3
"""
Script pour importer le fichier SQL dans le conteneur MySQL Docker
"""
import subprocess
import sys
import os
from pathlib import Path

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

def import_sql():
    """Importer le fichier SQL dans le conteneur MySQL"""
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
    
    print(f"Importation du fichier SQL: {sql_file}")
    print("Dans le conteneur: water_quality_mysql")
    
    try:
        # Copier le fichier SQL dans le conteneur
        copy_cmd = [
            'docker', 'cp',
            str(sql_file),
            'water_quality_mysql:/tmp/water_quality_db.sql'
        ]
        print(f"Exécution: {' '.join(copy_cmd)}")
        subprocess.run(copy_cmd, check=True)
        
        # Exécuter le fichier SQL dans MySQL
        exec_cmd = [
            'docker', 'exec', '-i',
            'water_quality_mysql',
            'mysql', '-uroot', '-prootpassword', 'water_quality_db'
        ]
        print(f"Exécution: {' '.join(exec_cmd)}")
        
        with open(sql_file, 'r', encoding='utf-8') as f:
            result = subprocess.run(
                exec_cmd,
                stdin=f,
                capture_output=True,
                text=True,
                check=True
            )
        
        print("✓ Base de données importée avec succès!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"Erreur lors de l'importation: {e}")
        if e.stderr:
            print(f"Erreur: {e.stderr}")
        return False
    except Exception as e:
        print(f"Erreur inattendue: {e}")
        return False

if __name__ == '__main__':
    success = import_sql()
    sys.exit(0 if success else 1)

