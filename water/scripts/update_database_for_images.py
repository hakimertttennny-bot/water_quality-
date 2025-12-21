"""
Script to add image_path column to existing database
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.database import WaterQualityDB
from mysql.connector import Error

def update_database():
    """Add image_path column to zones table if it doesn't exist"""
    db = WaterQualityDB()
    
    if not db.connect():
        print("❌ Erreur: Impossible de se connecter à la base de données.")
        return False
    
    try:
        cursor = db.connection.cursor()
        
        # Vérifier si la colonne existe déjà
        cursor.execute("""
            SELECT COUNT(*) 
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_SCHEMA = DATABASE() 
            AND TABLE_NAME = 'zones' 
            AND COLUMN_NAME = 'image_path'
        """)
        
        column_exists = cursor.fetchone()[0] > 0
        
        if column_exists:
            print("✅ La colonne 'image_path' existe déjà dans la table 'zones'.")
        else:
            # Ajouter la colonne
            alter_query = "ALTER TABLE zones ADD COLUMN image_path VARCHAR(255) DEFAULT NULL"
            cursor.execute(alter_query)
            db.connection.commit()
            print("✅ Colonne 'image_path' ajoutée avec succès à la table 'zones'.")
        
        cursor.close()
        db.disconnect()
        return True
        
    except Error as e:
        print(f"❌ Erreur lors de la mise à jour de la base de données: {e}")
        if db.connection:
            db.disconnect()
        return False

if __name__ == "__main__":
    print("🔄 Mise à jour de la base de données pour ajouter la colonne image_path...")
    if update_database():
        print("✅ Mise à jour terminée avec succès!")
    else:
        print("❌ Échec de la mise à jour.")

