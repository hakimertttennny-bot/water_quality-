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
IMAGES = [
    {
        "local": "water-streamlit-app:latest",
        "remote": f"{DOCKER_USERNAME}/{REPOSITORY_NAME}-streamlit:latest"
    },
    {
        "local": "water-citizen-notifier:latest",
        "remote": f"{DOCKER_USERNAME}/{REPOSITORY_NAME}-citizen-notifier:latest"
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
    
    # Taguer et pousser chaque image
    success_count = 0
    for image_info in IMAGES:
        local_image = image_info["local"]
        remote_image = image_info["remote"]
        
        print(f"\n\nTraitement de l'image: {local_image}")
        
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

