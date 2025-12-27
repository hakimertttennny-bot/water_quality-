#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script pour pousser les images Docker vers Docker Hub
"""
import subprocess
import sys
import io

# Configurer l'encodage UTF-8 pour stdout sur Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

DOCKER_USERNAME = "rydr517"
REPOSITORY_NAME = "water-prediction"

# Images à pousser avec leurs tags
# Note: Les noms locaux doivent correspondre aux noms des images construites par docker-compose
IMAGES = [
    {
        "name": "streamlit-app",
        "local": "water-streamlit-app",  # Nom généré par docker-compose
        "remote": f"{DOCKER_USERNAME}/{REPOSITORY_NAME}-streamlit:latest",
        "context": ".",  # Répertoire de build
        "dockerfile": "Dockerfile"
    },
    {
        "name": "data-simulation",
        "local": "water-data-simulation",  # Nom généré par docker-compose
        "remote": f"{DOCKER_USERNAME}/{REPOSITORY_NAME}-data-simulation:latest",
        "context": "./services/data-simulation",
        "dockerfile": "Dockerfile"
    },
    {
        "name": "incident-manager",
        "local": "water-incident-manager",  # Nom généré par docker-compose
        "remote": f"{DOCKER_USERNAME}/{REPOSITORY_NAME}-incident-manager:latest",
        "context": "./services/incident-manager",
        "dockerfile": "Dockerfile"
    },
    {
        "name": "citizen-notifier",
        "local": "water-citizen-notifier",  # Nom généré par docker-compose
        "remote": f"{DOCKER_USERNAME}/{REPOSITORY_NAME}-citizen-notifier:latest",
        "context": "./services/citizen-notifier",
        "dockerfile": "Dockerfile"
    }
]

def run_command(cmd, description):
    """Exécuter une commande et afficher le résultat"""
    print(f"\n{'='*60}")
    print(f"{description}")
    print(f"{'='*60}")
    print(f"Commande: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Erreur: {e}")
        if e.stderr:
            print(f"Erreur detaillee: {e.stderr}")
        return False

def build_image(context, dockerfile, image_name):
    """Construire une image Docker"""
    dockerfile_path = f"{context}/{dockerfile}" if context != "." else dockerfile
    cmd = ["docker", "build", "-t", image_name, "-f", dockerfile_path, context]
    return run_command(cmd, f"Construction de l'image: {image_name}")

def tag_image(local_image, remote_image):
    """Taguer une image Docker"""
    cmd = ["docker", "tag", local_image, remote_image]
    return run_command(cmd, f"Taggage de l'image: {local_image} -> {remote_image}")

def push_image(remote_image):
    """Pousser une image vers Docker Hub"""
    cmd = ["docker", "push", remote_image]
    return run_command(cmd, f"Push de l'image: {remote_image}")

def main():
    print("="*60)
    print("PUSH DES IMAGES DOCKER VERS DOCKER HUB")
    print("="*60)
    print(f"Utilisateur Docker Hub: {DOCKER_USERNAME}")
    print(f"Repository: {REPOSITORY_NAME}")
    print("="*60)
    
    # Vérifier si l'utilisateur est connecté à Docker Hub
    print("\nVerification de la connexion Docker Hub...")
    login_check = subprocess.run(
        ["docker", "info"],
        capture_output=True,
        text=True
    )
    
    if login_check.returncode != 0:
        print("Erreur: Impossible de se connecter à Docker.")
        print("Assurez-vous que Docker est en cours d'execution.")
        return False
    
    # Construire, taguer et pousser chaque image
    success_count = 0
    for image_info in IMAGES:
        image_name = image_info["name"]
        local_image = image_info["local"]
        remote_image = image_info["remote"]
        context = image_info.get("context", ".")
        dockerfile = image_info.get("dockerfile", "Dockerfile")
        
        print(f"\n\n{'='*60}")
        print(f"Traitement de l'image: {image_name}")
        print(f"{'='*60}")
        
        # Construire l'image si nécessaire
        # Option 1: Utiliser docker-compose pour construire (recommandé)
        print(f"[INFO] Construction avec docker-compose pour {image_name}...")
        compose_cmd = ["docker-compose", "build", image_name]
        compose_result = subprocess.run(compose_cmd, capture_output=True, text=True)
        
        if compose_result.returncode != 0:
            print(f"[ATTENTION] docker-compose build a echoue, tentative de build direct...")
            # Option 2: Build direct si docker-compose échoue
            if not build_image(context, dockerfile, local_image):
                print(f"[ERREUR] Echec de la construction de {local_image}")
                continue
        else:
            print(f"[OK] Image construite avec succes via docker-compose")
        
        # Vérifier que l'image existe maintenant
        check_cmd = ["docker", "images", "-q", local_image]
        check_result = subprocess.run(check_cmd, capture_output=True, text=True)
        
        if not check_result.stdout.strip():
            print(f"[ERREUR] L'image {local_image} n'existe pas apres la construction")
            print(f"[INFO] Verifiez que docker-compose a bien construit l'image")
            print(f"[INFO] Vous pouvez construire manuellement avec: docker-compose build {image_name}")
            print(f"[INFO] Ou verifier les images avec: docker images | grep {image_name}")
            continue
        else:
            print(f"[OK] Image {local_image} trouvee et prete pour le taggage")
        
        # Taguer l'image
        if not tag_image(local_image, remote_image):
            print(f"[ERREUR] Echec du taggage de {local_image}")
            continue
        
        # Pousser l'image
        if push_image(remote_image):
            print(f"[OK] Image {remote_image} poussee avec succes!")
            success_count += 1
        else:
            print(f"[ERREUR] Echec du push de {remote_image}")
    
    print("\n" + "="*60)
    print("RESUME")
    print("="*60)
    print(f"Images poussees avec succes: {success_count}/{len(IMAGES)}")
    
    if success_count == len(IMAGES):
        print("\n[SUCCES] Toutes les images ont ete poussees vers Docker Hub!")
        print(f"\nVous pouvez maintenant utiliser ces images avec:")
        for image_info in IMAGES:
            print(f"  docker pull {image_info['remote']}")
        return True
    else:
        print("\n[ATTENTION] Certaines images n'ont pas pu etre poussees.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

