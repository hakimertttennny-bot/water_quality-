"""
Script simple pour lancer Streamlit avec le bon environnement Python
"""
import subprocess
import sys
import os

print("=" * 60)
print("LANCEMENT DE L'APPLICATION STREAMLIT")
print("=" * 60)

# Vérifier scikit-learn
try:
    import sklearn
    version = sklearn.__version__
    print(f"✅ scikit-learn version: {version}")
    
    version_parts = [int(x) for x in version.split('.')]
    if version_parts < [1, 8, 0]:
        print(f"⚠️  Version {version} est inférieure à 1.8.0")
        print("📦 Mise à jour de scikit-learn...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "scikit-learn==1.8.0"])
        print("✅ scikit-learn mis à jour!")
    else:
        print(f"✅ Version compatible: {version}")
except ImportError:
    print("📦 Installation de scikit-learn 1.8.0...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "scikit-learn==1.8.0"])

# Vérifier les fichiers du modèle
print("\n📁 Vérification des fichiers du modèle...")
required_files = [
    'models/water_quality_model.pkl',
    'models/scaler.pkl',
    'models/imputer.pkl'
]

all_exist = True
for file_path in required_files:
    exists = os.path.exists(file_path)
    status = "✅" if exists else "❌"
    print(f"   {status} {file_path}")
    if not exists:
        all_exist = False

if not all_exist:
    print("\n⚠️  Certains fichiers sont manquants!")
    print("💡 Exécutez: python train_model_optimized.py")
    sys.exit(1)

# Vider le cache Streamlit
print("\n🧹 Vidage du cache Streamlit...")
try:
    subprocess.run([sys.executable, "-m", "streamlit", "cache", "clear"], 
                   capture_output=True, timeout=10)
    print("✅ Cache vidé")
except:
    print("⚠️  Impossible de vider le cache (ce n'est pas grave)")

# Lancer Streamlit
print("\n🚀 Lancement de Streamlit...")
print("=" * 60)
print("💡 Appuyez sur Ctrl+C pour arrêter l'application")
print("=" * 60)
print()

# Utiliser sys.executable pour garantir le même Python
subprocess.call([sys.executable, "-m", "streamlit", "run", "app.py"])

