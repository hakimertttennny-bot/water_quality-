FROM python:3.11-slim

WORKDIR /app

# Installer les dépendances système
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copier et installer les dépendances Python
COPY requirements.txt .

# Installer les dépendances avec timeout augmenté et retry
RUN pip install --no-cache-dir --default-timeout=300 --retries=10 -r requirements.txt || \
    (sleep 5 && pip install --no-cache-dir --default-timeout=300 --retries=10 -r requirements.txt)

# Copier le code de l'application
COPY main.py .

# Exposer le port
EXPOSE 8008

# Healthcheck avec période de démarrage plus longue pour attendre MySQL
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8008/health')" || exit 1

# Commande pour lancer l'application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8008", "--log-level", "info"]

