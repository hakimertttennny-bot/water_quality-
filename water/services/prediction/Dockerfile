FROM python:3.11-slim

WORKDIR /app

# Copier et installer les dépendances Python
COPY requirements.txt .

# Installer les dépendances avec timeout augmenté et retry
# Ne pas mettre à jour pip pour éviter les timeouts (version 24.0 est suffisante)
RUN pip install --no-cache-dir --default-timeout=300 --retries=10 -r requirements.txt || \
    (sleep 5 && pip install --no-cache-dir --default-timeout=300 --retries=10 -r requirements.txt)

# Copier le code de l'application
COPY main.py .
COPY model_wrappers.py .

# Note: Les modèles doivent être montés comme volume lors du déploiement
# Exemple: docker run -v /chemin/vers/water/models:/app/models ...
# Ou copiés manuellement dans le conteneur

# Exposer le port
EXPOSE 8002

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8002/health')" || exit 1

# Commande pour lancer l'application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]

