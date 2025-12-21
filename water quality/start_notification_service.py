"""
Script simple pour démarrer le service de notifications citoyennes
"""
import uvicorn

if __name__ == "__main__":
    print("=" * 60)
    print("SERVICE DE NOTIFICATIONS CITOYENNES")
    print("=" * 60)
    print("🚀 Démarrage du service de notifications...")
    print(f"📡 Port: 8004")
    print(f"📚 Documentation: http://localhost:8004/docs")
    print(f"🔍 Health Check: http://localhost:8004/health")
    print("=" * 60)
    print("💡 Appuyez sur CTRL+C pour arrêter le service\n")
    
    uvicorn.run(
        "citizen_notifier:app",
        host="0.0.0.0",
        port=8004,
        reload=True,
        log_level="info"
    )

