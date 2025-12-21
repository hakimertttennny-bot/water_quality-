"""
Citizen Notifier Service - Microservice indépendant pour les notifications citoyennes
Basé sur citizen_notifier.py mais transformé en microservice autonome
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uvicorn
import os

app = FastAPI(
    title="Citizen Notifier Service",
    description="Microservice de notifications pour les citoyens concernant la qualité de l'eau",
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
    notification_type: str = Field(default="info", description="Type: info, warning, alert")
    water_quality_status: Optional[str] = Field(None, description="Statut: potable, non_potable")
    confidence: Optional[float] = Field(None, ge=0, le=100, description="Niveau de confiance")
    recipient: Optional[str] = Field(None, description="Destinataire (optionnel)")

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
    recipient: Optional[str] = None

@app.get("/")
async def root():
    """Point d'entrée du service"""
    return {
        "service": "Citizen Notification Service",
        "status": "running",
        "version": "1.0.0",
        "endpoints": {
            "send": "/api/notifications/send",
            "list": "/api/notifications",
            "get": "/api/notifications/{notification_id}",
            "delete": "/api/notifications/{notification_id}",
            "health": "/health",
            "docs": "/docs"
        }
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
    """
    Envoyer une notification aux citoyens
    
    Cette fonction correspond à la fonction send_notification de citizen_notifier.py
    """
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
            "status": "sent",
            "recipient": notification.recipient
        }
        notifications_db.append(notification_data)
        
        # Simuler l'envoi (dans un vrai système, envoyer via SMS/Email/Push)
        print(f"📧 ENVOI NOTIFICATION à {notification.zone_name}: {notification.message}")
        if notification.recipient:
            print(f"   Destinataire: {notification.recipient}")
        if notification.water_quality_status:
            print(f"   Statut qualité: {notification.water_quality_status}")
        
        return NotificationResponse(**notification_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de l'envoi de la notification: {str(e)}")

@app.get("/api/notifications", response_model=List[NotificationResponse])
async def get_notifications(zone_name: Optional[str] = None, limit: int = 100):
    """
    Récupérer les notifications
    
    Cette fonction correspond à get_notifications de citizen_notifier.py
    """
    try:
        notifications = notifications_db.copy()
        
        if zone_name:
            notifications = [n for n in notifications if n["zone_name"] == zone_name]
        
        # Trier par date décroissante et limiter
        notifications.sort(key=lambda x: x["created_at"], reverse=True)
        notifications = notifications[:limit]
        
        return [NotificationResponse(**n) for n in notifications]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la récupération des notifications: {str(e)}")

@app.get("/api/notifications/{notification_id}", response_model=NotificationResponse)
async def get_notification(notification_id: int):
    """
    Récupérer une notification spécifique
    
    Cette fonction correspond à get_notification de citizen_notifier.py
    """
    try:
        if notification_id < 1 or notification_id > len(notifications_db):
            raise HTTPException(status_code=404, detail="Notification non trouvée")
        
        notification = notifications_db[notification_id - 1]
        return NotificationResponse(**notification)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

@app.delete("/api/notifications/{notification_id}")
async def delete_notification(notification_id: int):
    """
    Supprimer une notification
    
    Cette fonction correspond à delete_notification de citizen_notifier.py
    """
    try:
        if notification_id < 1 or notification_id > len(notifications_db):
            raise HTTPException(status_code=404, detail="Notification non trouvée")
        
        notifications_db.pop(notification_id - 1)
        return {"message": "Notification supprimée avec succès"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8004))
    print("=" * 60)
    print("CITIZEN NOTIFICATION SERVICE")
    print("=" * 60)
    print(f"Port: {port}")
    print(f"Documentation: http://localhost:{port}/docs")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")

