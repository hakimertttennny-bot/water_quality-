"""
Clerk Authentication Service - Microservice d'authentification avec Clerk
Service FastAPI qui gère l'authentification et l'autorisation via Clerk
"""
from fastapi import FastAPI, HTTPException, Depends, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
import uvicorn
import os
import hmac
import hashlib
import json
import jwt
import httpx
from pathlib import Path
from dotenv import load_dotenv

# Charger les variables d'environnement depuis le .env du projet parent
# Le .env se trouve dans water/.env, et ce fichier est dans water/services/clerk-auth/
current_file = Path(__file__).resolve()
project_root = current_file.parent.parent.parent  # Remonter jusqu'à water/
env_path = project_root / '.env'

if env_path.exists():
    load_dotenv(dotenv_path=env_path, override=True)
else:
    # Fallback: charger depuis le répertoire courant ou parent
    load_dotenv(override=True)

app = FastAPI(
    title="Clerk Authentication Service",
    description="Microservice d'authentification et d'autorisation utilisant Clerk",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration Clerk depuis les variables d'environnement
# Recharger explicitement après le chargement du .env
CLERK_PUBLISHABLE_KEY = os.getenv("CLERK_PUBLISHABLE_KEY", "")
CLERK_SECRET_KEY = os.getenv("CLERK_SECRET_KEY", "")
CLERK_WEBHOOK_SECRET = os.getenv("CLERK_WEBHOOK_SECRET", "")
CLERK_API_URL = os.getenv("CLERK_API_URL", "https://api.clerk.com/v1")

# Debug: afficher si les clés sont chargées
print(f"[DEBUG] Fichier .env cherché: {env_path}")
print(f"[DEBUG] Fichier .env existe: {env_path.exists()}")
print(f"[DEBUG] CLERK_SECRET_KEY chargé: {bool(CLERK_SECRET_KEY)} (longueur: {len(CLERK_SECRET_KEY) if CLERK_SECRET_KEY else 0})")
print(f"[DEBUG] CLERK_PUBLISHABLE_KEY chargé: {bool(CLERK_PUBLISHABLE_KEY)} (longueur: {len(CLERK_PUBLISHABLE_KEY) if CLERK_PUBLISHABLE_KEY else 0})")

# Cache simple pour les tokens validés (en production, utiliser Redis ou similaire)
token_cache = {}

# Modèles Pydantic
class UserInfo(BaseModel):
    """Informations utilisateur"""
    user_id: str
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    username: Optional[str] = None
    image_url: Optional[str] = None
    public_metadata: Optional[Dict[str, Any]] = None
    private_metadata: Optional[Dict[str, Any]] = None

class TokenValidationResponse(BaseModel):
    """Réponse de validation de token"""
    valid: bool
    user: Optional[UserInfo] = None
    session_id: Optional[str] = None
    expires_at: Optional[int] = None

class SessionInfo(BaseModel):
    """Informations de session"""
    session_id: str
    user_id: str
    status: str
    last_active_at: Optional[int] = None

class WebhookEvent(BaseModel):
    """Événement webhook Clerk"""
    object: str
    type: str
    data: Dict[str, Any]

# Endpoints

@app.get("/health")
async def health_check():
    """Vérification de santé du service"""
    return {
        "status": "healthy",
        "service": "clerk-auth",
        "version": "1.0.0",
        "clerk_configured": bool(CLERK_SECRET_KEY)
    }

@app.get("/")
async def root():
    """Point d'entrée du service"""
    return {
        "service": "Clerk Authentication Service",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.post("/api/auth/verify-token")
async def verify_token(
    authorization: Optional[str] = Header(None)
):
    """
    Vérifie un token Clerk et retourne les informations utilisateur
    
    Headers:
        Authorization: Bearer <token>
    """
    if not CLERK_SECRET_KEY:
        raise HTTPException(status_code=500, detail="Clerk n'est pas configuré")
    
    if not authorization:
        raise HTTPException(status_code=401, detail="Token manquant")
    
    # Extraire le token du header Authorization
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Format de token invalide")
    
    token = authorization.replace("Bearer ", "")
    
    # Vérifier le cache
    if token in token_cache:
        cached_data = token_cache[token]
        if datetime.now().timestamp() < cached_data.get("expires_at", 0):
            return TokenValidationResponse(**cached_data)
        else:
            del token_cache[token]
    
    try:
        # Vérifier le token avec l'API Clerk
        
        # D'abord, décoder le token JWT pour obtenir le session_id
        try:
            # Note: On ne vérifie pas la signature ici car Clerk utilise ses propres clés
            # On extrait juste le session_id
            decoded = jwt.decode(token, options={"verify_signature": False})
            session_id = decoded.get("sid") or decoded.get("session_id")
            
            if not session_id:
                raise HTTPException(status_code=401, detail="Session ID non trouvé dans le token")
                
        except jwt.DecodeError:
            raise HTTPException(status_code=401, detail="Token JWT invalide")
        
        # Vérifier la session avec Clerk API
        async with httpx.AsyncClient() as client:
            # Récupérer les informations de session
            session_response = await client.get(
                f"{CLERK_API_URL}/sessions/{session_id}",
                headers={
                    "Authorization": f"Bearer {CLERK_SECRET_KEY}",
                    "Content-Type": "application/json"
                },
                timeout=10.0
            )
            
            if session_response.status_code == 200:
                session_data = session_response.json()
                user_id = session_data.get("user_id")
                
                if not user_id:
                    raise HTTPException(status_code=401, detail="User ID non trouvé dans la session")
                
                # Récupérer les informations utilisateur
                user_response = await client.get(
                    f"{CLERK_API_URL}/users/{user_id}",
                    headers={
                        "Authorization": f"Bearer {CLERK_SECRET_KEY}",
                        "Content-Type": "application/json"
                    },
                    timeout=10.0
                )
                
                if user_response.status_code == 200:
                    user_data = user_response.json()
                    
                    # Extraire les emails
                    email_addresses = user_data.get("email_addresses", [])
                    primary_email = email_addresses[0].get("email_address") if email_addresses else None
                    
                    user_info = UserInfo(
                        user_id=user_id,
                        email=primary_email,
                        first_name=user_data.get("first_name"),
                        last_name=user_data.get("last_name"),
                        username=user_data.get("username"),
                        image_url=user_data.get("image_url"),
                        public_metadata=user_data.get("public_metadata", {}),
                        private_metadata=user_data.get("private_metadata", {})
                    )
                    
                    # Utiliser exp du token JWT décodé
                    expires_at = decoded.get("exp", 0)
                    
                    result = TokenValidationResponse(
                        valid=True,
                        user=user_info,
                        session_id=session_id,
                        expires_at=expires_at
                    )
                    
                    # Mettre en cache
                    token_cache[token] = result.dict()
                    
                    return result
                else:
                    raise HTTPException(status_code=401, detail="Impossible de récupérer les informations utilisateur")
            else:
                raise HTTPException(status_code=401, detail="Session invalide ou expirée")
            
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Erreur de connexion à Clerk: {str(e)}")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token JWT invalide")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la vérification: {str(e)}")

@app.get("/api/auth/user")
async def get_user_info(
    authorization: Optional[str] = Header(None)
):
    """
    Obtient les informations de l'utilisateur actuel
    
    Headers:
        Authorization: Bearer <token>
    """
    token_response = await verify_token(authorization)
    if not token_response.valid or not token_response.user:
        raise HTTPException(status_code=401, detail="Utilisateur non authentifié")
    
    return token_response.user

@app.get("/api/auth/check-admin")
async def check_admin(
    authorization: Optional[str] = Header(None)
):
    """
    Vérifie si l'utilisateur est un administrateur
    
    Headers:
        Authorization: Bearer <token>
    """
    token_response = await verify_token(authorization)
    if not token_response.valid or not token_response.user:
        raise HTTPException(status_code=401, detail="Utilisateur non authentifié")
    
    # Vérifier le rôle admin dans les métadonnées publiques
    user_metadata = token_response.user.public_metadata or {}
    is_admin = user_metadata.get("role") == "admin" or user_metadata.get("admin") == True
    
    return {
        "is_admin": is_admin,
        "user_id": token_response.user.user_id,
        "role": user_metadata.get("role")
    }

@app.post("/api/webhooks/clerk")
async def clerk_webhook(
    request: Request,
    svix_id: Optional[str] = Header(None, alias="svix-id"),
    svix_timestamp: Optional[str] = Header(None, alias="svix-timestamp"),
    svix_signature: Optional[str] = Header(None, alias="svix-signature")
):
    """
    Endpoint webhook pour recevoir les événements Clerk
    
    Note: En production, vérifiez la signature Svix pour la sécurité
    """
    if not CLERK_WEBHOOK_SECRET:
        raise HTTPException(status_code=500, detail="Webhook secret non configuré")
    
    try:
        body = await request.body()
        
        # Vérifier la signature Svix (simplifié - en production, utiliser la bibliothèque Svix)
        # Pour l'instant, on accepte tous les webhooks (À AMÉLIORER EN PRODUCTION)
        
        event_data = json.loads(body)
        
        event_type = event_data.get("type")
        event_object = event_data.get("object", "unknown")
        
        # Log l'événement (en production, traiter selon le type)
        print(f"[WEBHOOK] {event_object}.{event_type}: {event_data.get('data', {}).get('id')}")
        
        # Traiter différents types d'événements
        if event_type == "user.created":
            # Nouvel utilisateur créé
            user_id = event_data.get("data", {}).get("id")
            print(f"[WEBHOOK] Nouvel utilisateur créé: {user_id}")
        
        elif event_type == "user.updated":
            # Utilisateur mis à jour
            user_id = event_data.get("data", {}).get("id")
            print(f"[WEBHOOK] Utilisateur mis à jour: {user_id}")
        
        elif event_type == "session.created" or event_type == "session.ended":
            # Session créée ou terminée
            session_id = event_data.get("data", {}).get("id")
            print(f"[WEBHOOK] Session {event_type}: {session_id}")
            
            # Invalider le cache si la session est terminée
            if event_type == "session.ended":
                # Note: En production, utiliser un système de cache distribué
                pass
        
        return {"status": "ok", "event": event_type}
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Body JSON invalide")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors du traitement du webhook: {str(e)}")

@app.delete("/api/auth/logout")
async def logout(
    authorization: Optional[str] = Header(None)
):
    """
    Déconnecte l'utilisateur (invalide le cache local)
    
    Note: La déconnexion réelle se fait côté Clerk
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token manquant")
    
    token = authorization.replace("Bearer ", "")
    
    # Supprimer du cache local
    if token in token_cache:
        del token_cache[token]
    
    return {"status": "logged_out", "message": "Cache local invalidé"}

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8005))
    print("=" * 60)
    print("CLERK AUTHENTICATION SERVICE")
    print("=" * 60)
    print(f"Port: {port}")
    print(f"Documentation: http://localhost:{port}/docs")
    print(f"Clerk configured: {bool(CLERK_SECRET_KEY)}")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")

