"""
Incident Manager Service - Microservice indépendant pour la gestion des incidents
Service FastAPI qui gère les incidents liés à la qualité de l'eau
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
import uvicorn
import json
import os
import uuid

app = FastAPI(
    title="Incident Manager Service",
    description="Microservice de gestion des incidents liés à la qualité de l'eau",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class IncidentSeverity(str, Enum):
    """Sévérité d'un incident"""
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"

class IncidentStatus(str, Enum):
    """Statut d'un incident"""
    ouvert = "Ouvert"
    en_cours = "En cours"
    resolu = "Résolu"
    ferme = "Fermé"

class IncidentCreate(BaseModel):
    """Modèle pour créer un incident"""
    zone_id: Optional[int] = Field(None, description="ID de la zone")
    zone_name: str = Field(..., description="Nom de la zone")
    description: str = Field(..., min_length=1, description="Description de l'incident")
    severity: IncidentSeverity = Field(default=IncidentSeverity.medium, description="Sévérité")
    location: Optional[str] = Field(None, description="Localisation détaillée")

class IncidentUpdate(BaseModel):
    """Modèle pour mettre à jour un incident"""
    status: Optional[IncidentStatus] = Field(None, description="Nouveau statut")
    resolution: Optional[str] = Field(None, description="Résolution de l'incident")
    severity: Optional[IncidentSeverity] = Field(None, description="Nouvelle sévérité")

class IncidentResponse(BaseModel):
    """Réponse d'un incident"""
    incident_id: str
    zone_id: Optional[int]
    zone_name: str
    description: str
    severity: str
    status: str
    location: Optional[str]
    resolution: Optional[str]
    created_at: str
    updated_at: str

# Stockage en mémoire (dans un vrai système, utiliser une base de données)
incidents_db: List[dict] = []

# Répertoire pour les rapports JSON
INCIDENT_REPORTS_DIR = "incident_reports"
os.makedirs(INCIDENT_REPORTS_DIR, exist_ok=True)

def save_incident_report(incident: dict):
    """Sauvegarder un incident dans un fichier JSON"""
    try:
        filename = f"{INCIDENT_REPORTS_DIR}/incident_{incident['incident_id']}.json"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(incident, f, indent=4, ensure_ascii=False, default=str)
        print(f"📄 Rapport JSON généré: {filename}")
    except Exception as e:
        print(f"⚠️ Erreur lors de la sauvegarde du rapport: {e}")

@app.get("/")
async def root():
    """Point d'entrée du service"""
    return {
        "service": "Incident Manager Service",
        "status": "running",
        "version": "1.0.0",
        "endpoints": {
            "create": "/api/incidents",
            "list": "/api/incidents",
            "get": "/api/incidents/{incident_id}",
            "update": "/api/incidents/{incident_id}",
            "delete": "/api/incidents/{incident_id}",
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
        "incidents_count": len(incidents_db),
        "open_incidents": len([i for i in incidents_db if i["status"] == "Ouvert"])
    }

@app.post("/api/incidents/test")
async def test_create_incident():
    """Endpoint de test pour vérifier que la création d'incident fonctionne"""
    try:
        test_incident = IncidentCreate(
            zone_name="Zone Test",
            description="Test de création d'incident",
            severity=IncidentSeverity.medium
        )
        result = await create_incident(test_incident)
        return {
            "success": True,
            "message": "Test réussi",
            "incident": result
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Erreur: {str(e)}"
        }

@app.post("/api/incidents", response_model=IncidentResponse)
async def create_incident(incident: IncidentCreate):
    """
    Créer un nouvel incident
    
    Cette fonction correspond à la fonctionnalité de création d'incidents
    """
    try:
        print(f"📥 Requête de création d'incident reçue:")
        print(f"   - Zone: {incident.zone_name}")
        print(f"   - Description: {incident.description[:100]}...")
        print(f"   - Sévérité: {incident.severity}")
        print(f"   - Zone ID: {incident.zone_id}")
        
        incident_id = str(uuid.uuid4())
        now = datetime.now().isoformat()
        
        incident_data = {
            "incident_id": incident_id,
            "zone_id": incident.zone_id,
            "zone_name": incident.zone_name,
            "description": incident.description,
            "severity": incident.severity.value,
            "status": IncidentStatus.ouvert.value,
            "location": incident.location,
            "resolution": None,
            "created_at": now,
            "updated_at": now
        }
        
        incidents_db.append(incident_data)
        
        # Sauvegarder le rapport JSON
        save_incident_report(incident_data)
        
        print(f"✅ NOUVEL INCIDENT créé: {incident_id} - {incident.zone_name} - Sévérité: {incident.severity.value}")
        print(f"   Total incidents en base: {len(incidents_db)}")
        
        return IncidentResponse(**incident_data)
    except ValueError as e:
        print(f"❌ Erreur de validation: {e}")
        raise HTTPException(status_code=400, detail=f"Erreur de validation: {str(e)}")
    except Exception as e:
        print(f"❌ Erreur lors de la création de l'incident: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erreur lors de la création de l'incident: {str(e)}")

@app.get("/api/incidents", response_model=List[IncidentResponse])
async def get_incidents(
    zone_name: Optional[str] = None,
    status: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 100
):
    """
    Récupérer la liste des incidents
    
    Permet de filtrer par zone, statut, sévérité
    """
    try:
        print(f"📥 Requête GET /api/incidents reçue:")
        print(f"   - Total incidents en mémoire: {len(incidents_db)}")
        print(f"   - Filtres: zone_name={zone_name}, status={status}, severity={severity}, limit={limit}")
        
        filtered_incidents = incidents_db.copy()
        
        if zone_name:
            filtered_incidents = [i for i in filtered_incidents if i["zone_name"] == zone_name]
            print(f"   - Après filtre zone_name: {len(filtered_incidents)} incidents")
        
        if status:
            filtered_incidents = [i for i in filtered_incidents if i["status"] == status]
            print(f"   - Après filtre status: {len(filtered_incidents)} incidents")
        
        if severity:
            filtered_incidents = [i for i in filtered_incidents if i["severity"] == severity]
            print(f"   - Après filtre severity: {len(filtered_incidents)} incidents")
        
        # Trier par date décroissante et limiter
        filtered_incidents.sort(key=lambda x: x["created_at"], reverse=True)
        filtered_incidents = filtered_incidents[:limit]
        
        print(f"✅ Retour de {len(filtered_incidents)} incidents")
        
        return [IncidentResponse(**incident) for incident in filtered_incidents]
    except Exception as e:
        print(f"❌ Erreur lors de la récupération des incidents: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erreur lors de la récupération des incidents: {str(e)}")

@app.get("/api/incidents/{incident_id}", response_model=IncidentResponse)
async def get_incident(incident_id: str):
    """Récupérer un incident spécifique"""
    try:
        incident = next((i for i in incidents_db if i["incident_id"] == incident_id), None)
        
        if not incident:
            raise HTTPException(status_code=404, detail="Incident non trouvé")
        
        return IncidentResponse(**incident)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

@app.put("/api/incidents/{incident_id}", response_model=IncidentResponse)
async def update_incident(incident_id: str, update: IncidentUpdate):
    """
    Mettre à jour un incident
    
    Permet de changer le statut, la résolution, ou la sévérité
    """
    try:
        incident = next((i for i in incidents_db if i["incident_id"] == incident_id), None)
        
        if not incident:
            raise HTTPException(status_code=404, detail="Incident non trouvé")
        
        # Mettre à jour les champs
        if update.status:
            incident["status"] = update.status.value
        if update.resolution:
            incident["resolution"] = update.resolution
        if update.severity:
            incident["severity"] = update.severity.value
        
        incident["updated_at"] = datetime.now().isoformat()
        
        # Sauvegarder à nouveau le rapport JSON
        save_incident_report(incident)
        
        print(f"📝 INCIDENT mis à jour: {incident_id} - Statut: {incident['status']}")
        
        return IncidentResponse(**incident)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

@app.delete("/api/incidents/{incident_id}")
async def delete_incident(incident_id: str):
    """Supprimer un incident"""
    try:
        global incidents_db
        incident = next((i for i in incidents_db if i["incident_id"] == incident_id), None)
        
        if not incident:
            raise HTTPException(status_code=404, detail="Incident non trouvé")
        
        incidents_db = [i for i in incidents_db if i["incident_id"] != incident_id]
        
        # Supprimer le fichier JSON
        filename = f"{INCIDENT_REPORTS_DIR}/incident_{incident_id}.json"
        if os.path.exists(filename):
            os.remove(filename)
        
        return {"message": "Incident supprimé avec succès"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8003))
    print("=" * 60)
    print("INCIDENT MANAGER SERVICE")
    print("=" * 60)
    print(f"Port: {port}")
    print(f"Documentation: http://localhost:{port}/docs")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")

