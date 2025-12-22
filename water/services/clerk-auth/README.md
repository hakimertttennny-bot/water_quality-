# Clerk Authentication Service

Microservice d'authentification et d'autorisation utilisant Clerk.

## 📋 Description

Ce service gère l'authentification et l'autorisation pour le système de qualité d'eau via Clerk. Il expose des endpoints pour:
- Vérifier les tokens d'authentification
- Obtenir les informations utilisateur
- Vérifier les rôles et permissions
- Recevoir les webhooks Clerk

## 🚀 Démarrage

### Localement

```bash
cd services/clerk-auth

# Configurer les variables d'environnement
export CLERK_PUBLISHABLE_KEY=pk_test_...
export CLERK_SECRET_KEY=sk_test_...
export CLERK_WEBHOOK_SECRET=whsec_...

# Installer les dépendances
pip install -r requirements.txt

# Lancer le service
python main.py
```

### Avec Docker

```bash
cd services/clerk-auth

# Build l'image
docker build -t clerk-auth-service .

# Run le container
docker run -p 8005:8005 \
  -e CLERK_PUBLISHABLE_KEY=pk_test_... \
  -e CLERK_SECRET_KEY=sk_test_... \
  -e CLERK_WEBHOOK_SECRET=whsec_... \
  clerk-auth-service
```

## 📝 Variables d'environnement

| Variable | Description | Requis |
|----------|-------------|--------|
| `CLERK_PUBLISHABLE_KEY` | Clé publique Clerk | Oui |
| `CLERK_SECRET_KEY` | Clé secrète Clerk | Oui |
| `CLERK_WEBHOOK_SECRET` | Secret pour les webhooks | Recommandé |
| `CLERK_API_URL` | URL de l'API Clerk (défaut: https://api.clerk.com/v1) | Non |
| `PORT` | Port du service (défaut: 8005) | Non |

## 🔌 Endpoints

### GET /health
Vérification de santé du service.

### POST /api/auth/verify-token
Vérifie un token Clerk et retourne les informations utilisateur.

**Headers:**
```
Authorization: Bearer <token>
```

**Réponse:**
```json
{
  "valid": true,
  "user": {
    "user_id": "user_xxx",
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "username": "johndoe",
    "image_url": "https://...",
    "public_metadata": {},
    "private_metadata": {}
  },
  "session_id": "sess_xxx",
  "expires_at": 1234567890
}
```

### GET /api/auth/user
Obtient les informations de l'utilisateur actuel.

**Headers:**
```
Authorization: Bearer <token>
```

### GET /api/auth/check-admin
Vérifie si l'utilisateur est un administrateur.

**Headers:**
```
Authorization: Bearer <token>
```

**Réponse:**
```json
{
  "is_admin": true,
  "user_id": "user_xxx",
  "role": "admin"
}
```

### POST /api/webhooks/clerk
Endpoint webhook pour recevoir les événements Clerk.

### DELETE /api/auth/logout
Invalide le cache local du token.

## 📚 Documentation

Une fois le service démarré, accédez à:
- **Documentation Swagger:** http://localhost:8005/docs
- **Documentation ReDoc:** http://localhost:8005/redoc

## 🔧 Configuration Clerk

1. Créez un compte sur [Clerk](https://clerk.com)
2. Créez une nouvelle application
3. Récupérez vos clés depuis le dashboard Clerk
4. Configurez les webhooks dans Clerk pour pointer vers: `https://azaria-ontological-laithly.ngrok-free.dev/api/webhooks/clerk`

### Configuration avec Ngrok

Pour configurer Clerk avec ngrok, consultez :
- `../../CLERK_NGROK_CONFIG.md` - Guide complet de configuration
- `../../CLERK_ENDPOINTS.md` - Liste des endpoints à configurer

**URL Ngrok actuelle :** `https://azaria-ontological-laithly.ngrok-free.dev/`

## 🔐 Sécurité

⚠️ **Important pour la production:**
- Vérifiez toujours la signature des webhooks Svix
- Utilisez HTTPS en production
- Ne commitez jamais vos clés secrètes
- Utilisez un système de cache distribué (Redis) au lieu du cache en mémoire

## 🔗 Intégration avec Streamlit

Pour intégrer ce service avec Streamlit, utilisez les headers Authorization:

```python
import requests

token = "your_clerk_token"
headers = {"Authorization": f"Bearer {token}"}

# Vérifier le token
response = requests.post(
    "http://localhost:8005/api/auth/verify-token",
    headers=headers
)

if response.json()["valid"]:
    user = response.json()["user"]
    print(f"Connecté en tant que: {user['email']}")
```

