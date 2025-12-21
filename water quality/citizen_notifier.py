"""
Service de notifications pour les citoyens
Service FastAPI qui écoute sur le port 8004 pour envoyer des notifications
aux citoyens concernant la qualité de l'eau
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
import uvicorn
import threading
import time
import os

app = FastAPI(
    title="Citizen Notification Service",
    description="Service de notifications pour les citoyens concernant la qualité de l'eau",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Stockage en mémoire des notifications (dans un vrai système, utiliser une base de données)
notifications_db = []

class NotificationRequest(BaseModel):
    """Modèle pour créer une notification"""
    zone_name: str = Field(..., description="Nom de la zone")
    message: str = Field(..., description="Message de notification")
    notification_type: str = Field(default="info", description="Type de notification: info, warning, alert")
    water_quality_status: Optional[str] = Field(None, description="Statut de la qualité de l'eau: potable, non_potable")
    confidence: Optional[float] = Field(None, ge=0, le=100, description="Niveau de confiance de la prédiction")

class NotificationResponse(BaseModel):
    """Réponse de notification"""
    notification_id: int
    zone_name: str
    message: str
    notification_type: str
    water_quality_status: Optional[str]
    confidence: Optional[float]
    created_at: str
    status: str = "sent"

@app.get("/")
async def root():
    """Point d'entrée du service"""
    return {
        "service": "Citizen Notification Service",
        "status": "running",
        "port": 8004,
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """Vérification de santé du service"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "notifications_count": len(notifications_db)
    }

@app.post("/api/notifications/send", response_model=NotificationResponse)
async def send_notification(notification: NotificationRequest):
    """Envoyer une notification aux citoyens"""
    try:
        notification_id = len(notifications_db) + 1
        notification_data = {
            "notification_id": notification_id,
            "zone_name": notification.zone_name,
            "message": notification.message,
            "notification_type": notification.notification_type,
            "water_quality_status": notification.water_quality_status,
            "confidence": notification.confidence,
            "created_at": datetime.now().isoformat(),
            "status": "sent"
        }
        notifications_db.append(notification_data)
        
        return NotificationResponse(**notification_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de l'envoi de la notification: {str(e)}")

@app.get("/api/notifications", response_model=List[NotificationResponse])
async def get_notifications(zone_name: Optional[str] = None, limit: int = 100):
    """Récupérer les notifications"""
    notifications = notifications_db.copy()
    
    if zone_name:
        notifications = [n for n in notifications if n["zone_name"] == zone_name]
    
    # Trier par date décroissante et limiter
    notifications.sort(key=lambda x: x["created_at"], reverse=True)
    notifications = notifications[:limit]
    
    return [NotificationResponse(**n) for n in notifications]

@app.get("/api/notifications/{notification_id}", response_model=NotificationResponse)
async def get_notification(notification_id: int):
    """Récupérer une notification spécifique"""
    if notification_id < 1 or notification_id > len(notifications_db):
        raise HTTPException(status_code=404, detail="Notification non trouvée")
    
    notification = notifications_db[notification_id - 1]
    return NotificationResponse(**notification)

@app.delete("/api/notifications/{notification_id}")
async def delete_notification(notification_id: int):
    """Supprimer une notification"""
    if notification_id < 1 or notification_id > len(notifications_db):
        raise HTTPException(status_code=404, detail="Notification non trouvée")
    
    notifications_db.pop(notification_id - 1)
    return {"message": "Notification supprimée avec succès"}

def start_notification_service(host="0.0.0.0", port=8004):
    """Démarrer le service de notifications"""
    print(f"🚀 Démarrage du service de notifications sur le port {port}...")
    try:
        uvicorn.run(app, host=host, port=port, log_level="info")
    except Exception as e:
        print(f"❌ Erreur lors du démarrage du service de notifications: {e}")

def start_service_in_background(host="0.0.0.0", port=8004):
    """Démarrer le service en arrière-plan dans un thread séparé"""
    def run_service():
        start_notification_service(host=host, port=port)
    
    thread = threading.Thread(target=run_service, daemon=True)
    thread.start()
    return thread

if __name__ == "__main__":
    print("=" * 60)
    print("SERVICE DE NOTIFICATIONS CITOYENNES")
    print("=" * 60)
    print(f"Port: 8004")
    print(f"Documentation: http://localhost:8004/docs")
    print("=" * 60)
    start_notification_service()

