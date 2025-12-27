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

# Installer les dépendances Python avec timeout augmenté
RUN pip install --no-cache-dir --default-timeout=300 --retries=10 -r requirements.txt || \
    (sleep 5 && pip install --no-cache-dir --default-timeout=300 --retries=10 -r requirements.txt) && \
    pip cache purge

# Copier uniquement les fichiers nécessaires pour l'application
COPY app.py .

# Copier le répertoire shared (contient database.py, model_wrappers.py, simulate.py)
COPY shared/ ./shared/

# Créer le répertoire models et copier les modèles
# Note: Le dossier models/ doit exister dans le contexte de build
RUN mkdir -p ./models/
COPY models/ ./models/

# Créer les répertoires nécessaires
RUN mkdir -p images/regions .streamlit

# Définir les variables d'environnement pour Streamlit
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

# Exposer le port Streamlit (par défaut 8501)
EXPOSE 8501

# Commande de santé pour vérifier que le conteneur fonctionne
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Commande pour lancer l'application Streamlit
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]

