"""
Database setup script - Run this to initialize the database
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.database import WaterQualityDB

def setup_database():
    """Initialize database and create tables"""
    print("Setting up database...")
    
    db = WaterQualityDB()
    
    
    if db.create_database():
     
        if db.create_tables():
            print("\n Database setup completed successfully!")
            
            
            sample_zones = [
                "Downtown Tetouan",
                "Martil",
                "M'diq",
                "Fnideq",
                "Tetouan Center",
                "Tetouan North",
                "Tetouan South"
            ]
            
            print("\nAdding sample zones...")
            for zone in sample_zones:
                zone_id = db.add_zone(zone, 'Tetouan')
                if zone_id:
                    print(f"Added zone: {zone}")
            
            db.disconnect()
            return True
        else:
            print(" Failed to create tables")
            return False
    else:
        print("Failed to create database")
        return False

if __name__ == "__main__":
    setup_database()

