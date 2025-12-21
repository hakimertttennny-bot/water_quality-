"""
Simple script to start the API server
"""
import uvicorn

if __name__ == "__main__":
    print("🚀 Starting Water Quality Prediction API...")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("🔍 ReDoc Documentation: http://localhost:8000/redoc")
    print("💡 Press CTRL+C to stop the server\n")
    
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

