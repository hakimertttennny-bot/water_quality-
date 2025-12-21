# Utiliser une image Python officielle comme base
FROM python:3.11-slim

# Définir le répertoire de travail
WORKDIR /app

# Installer les dépendances système nécessaires
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copier d'abord requirements.txt pour bénéficier du cache Docker
COPY requirements.txt .

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt && \
    pip cache purge

# Copier uniquement les fichiers nécessaires pour l'application
COPY app.py .
COPY database.py .
COPY populate_database.py .
COPY setup_database.py .
COPY add_missing_zone_data.py .
COPY model_wrappers.py .

# Copier les modèles (nécessaires pour l'application)
COPY models/ ./models/

# Créer les répertoires nécessaires
RUN mkdir -p images/regions .streamlit

# Copier la configuration Streamlit (si elle existe)
COPY .streamlit/ ./.streamlit/

# Exposer le port Streamlit (par défaut 8501)
EXPOSE 8501

# Commande de santé pour vérifier que le conteneur fonctionne
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Commande pour lancer l'application Streamlit
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]

