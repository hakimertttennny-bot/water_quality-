"""
MySQL database utilities for water quality monitoring
"""
import mysql.connector
from mysql.connector import Error
import pandas as pd
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

class WaterQualityDB:
    def __init__(self):
        self.connection = None
        self.config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'database': os.getenv('DB_NAME', 'water_quality_db'),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', ''),
            'port': int(os.getenv('DB_PORT', 3306))
        }
    
    def connect(self):
        """Establish database connection"""
        try:
            self.connection = mysql.connector.connect(**self.config)
            if self.connection.is_connected():
                return True
        except Error as e:
            # Print error for debugging but don't show in Streamlit UI
            print(f"Error connecting to MySQL: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error connecting to MySQL: {e}")
            return False
    
    def disconnect(self):
        """Close database connection"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print(" MySQL connection closed")
    
    def create_database(self):
        """Create database if it doesn't exist"""
        try:
            # Connect without database first
            temp_config = self.config.copy()
            temp_config.pop('database')
            temp_conn = mysql.connector.connect(**temp_config)
            cursor = temp_conn.cursor()
            
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.config['database']}")
            print(f" Database '{self.config['database']}' ready")
            
            cursor.close()
            temp_conn.close()
            
            # Now connect to the database
            self.connect()
            return True
        except Error as e:
            print(f" Error creating database: {e}")
            return False
    
    def create_tables(self):
        """Create necessary tables"""
        try:
            cursor = self.connection.cursor()
            
            # Create zones table
            zones_table = """
            CREATE TABLE IF NOT EXISTS zones (
                zone_id INT AUTO_INCREMENT PRIMARY KEY,
                zone_name VARCHAR(100) NOT NULL UNIQUE,
                region VARCHAR(100) DEFAULT 'Tetouan',
                image_path VARCHAR(255) DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_zone_name (zone_name)
            )
            """
            
            # Try to add image_path column if it doesn't exist (for existing databases)
            try:
                alter_query = "ALTER TABLE zones ADD COLUMN image_path VARCHAR(255) DEFAULT NULL"
                cursor.execute(alter_query)
                self.connection.commit()
            except Error as e:
                # Column might already exist, ignore error
                if "Duplicate column name" not in str(e):
                    print(f" Note: {e}")
                pass
            
            # Create water_quality_records table
            records_table = """
            CREATE TABLE IF NOT EXISTS water_quality_records (
                record_id INT AUTO_INCREMENT PRIMARY KEY,
                zone_id INT NOT NULL,
                ph DECIMAL(5,2),
                hardness DECIMAL(10,2),
                solids DECIMAL(10,2),
                chloramines DECIMAL(8,2),
                sulfate DECIMAL(8,2),
                conductivity DECIMAL(10,2),
                organic_carbon DECIMAL(8,2),
                trihalomethanes DECIMAL(8,2),
                turbidity DECIMAL(8,2),
                predicted_potability INT,
                prediction_confidence DECIMAL(5,2),
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (zone_id) REFERENCES zones(zone_id) ON DELETE CASCADE,
                INDEX idx_zone_id (zone_id),
                INDEX idx_recorded_at (recorded_at)
            )
            """
            
            # Create incidents table
            incidents_table = """
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id INT AUTO_INCREMENT PRIMARY KEY,
                zone_id INT NOT NULL,
                description TEXT NOT NULL,
                severity ENUM('low', 'medium', 'high') DEFAULT 'medium',
                status ENUM('Ouvert', 'En cours', 'Résolu', 'Fermé') DEFAULT 'Ouvert',
                resolution TEXT DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (zone_id) REFERENCES zones(zone_id) ON DELETE CASCADE,
                INDEX idx_zone_id_incident (zone_id),
                INDEX idx_status (status),
                INDEX idx_created_at (created_at)
            )
            """
            
            cursor.execute(zones_table)
            cursor.execute(records_table)
            
            # Try to create incidents table
            try:
                cursor.execute(incidents_table)
            except Error as e:
                if "Duplicate column name" not in str(e):
                    print(f" Note: {e}")
                pass
            
            self.connection.commit()
            
            print(" Tables created successfully")
            cursor.close()
            return True
        except Error as e:
            print(f" Error creating tables: {e}")
            return False
    
    def add_zone(self, zone_name, region='Tetouan', image_path=None):
        """Add a new zone"""
        try:
            cursor = self.connection.cursor()
            query = "INSERT INTO zones (zone_name, region, image_path) VALUES (%s, %s, %s)"
            cursor.execute(query, (zone_name, region, image_path))
            self.connection.commit()
            zone_id = cursor.lastrowid
            cursor.close()
            return zone_id
        except Error as e:
            print(f" Error adding zone: {e}")
            return None
    
    def get_zone_id(self, zone_name):
        """Get zone ID by name"""
        try:
            cursor = self.connection.cursor()
            query = "SELECT zone_id FROM zones WHERE zone_name = %s"
            cursor.execute(query, (zone_name,))
            result = cursor.fetchone()
            cursor.close()
            return result[0] if result else None
        except Error as e:
            print(f" Error getting zone ID: {e}")
            return None
    
    def get_all_zones(self):
        """Get all zones"""
        try:
            query = "SELECT zone_id, zone_name, region, image_path FROM zones ORDER BY zone_name"
            df = pd.read_sql(query, self.connection)
            return df
        except Error as e:
            print(f" Error getting zones: {e}")
            return pd.DataFrame()
    
    def update_zone_image(self, zone_id, image_path):
        """Update the image path for a zone"""
        try:
            cursor = self.connection.cursor()
            query = "UPDATE zones SET image_path = %s WHERE zone_id = %s"
            cursor.execute(query, (image_path, zone_id))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f" Error updating zone image: {e}")
            return False
    
    def get_zone_image(self, zone_id):
        """Get the image path for a zone"""
        try:
            cursor = self.connection.cursor()
            query = "SELECT image_path FROM zones WHERE zone_id = %s"
            cursor.execute(query, (zone_id,))
            result = cursor.fetchone()
            cursor.close()
            return result[0] if result and result[0] else None
        except Error as e:
            print(f" Error getting zone image: {e}")
            return None
    
    def insert_water_quality_record(self, zone_id, water_data, prediction, confidence):
        """Insert a water quality record"""
        try:
            cursor = self.connection.cursor()
            query = """
            INSERT INTO water_quality_records 
            (zone_id, ph, hardness, solids, chloramines, sulfate, conductivity, 
             organic_carbon, trihalomethanes, turbidity, predicted_potability, prediction_confidence)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            values = (
                zone_id,
                water_data.get('ph'),
                water_data.get('hardness'),
                water_data.get('solids'),
                water_data.get('chloramines'),
                water_data.get('sulfate'),
                water_data.get('conductivity'),
                water_data.get('organic_carbon'),
                water_data.get('trihalomethanes'),
                water_data.get('turbidity'),
                prediction,
                confidence
            )
            cursor.execute(query, values)
            self.connection.commit()
            record_id = cursor.lastrowid
            cursor.close()
            return record_id
        except Error as e:
            print(f" Error inserting record: {e}")
            return None
    
    def get_zone_records(self, zone_id, limit=100):
        """Get water quality records for a zone"""
        try:
            query = """
            SELECT r.*, z.zone_name, z.region
            FROM water_quality_records r
            JOIN zones z ON r.zone_id = z.zone_id
            WHERE r.zone_id = %s
            ORDER BY r.recorded_at DESC
            LIMIT %s
            """
            df = pd.read_sql(query, self.connection, params=(zone_id, limit))
            return df
        except Error as e:
            print(f" Error getting records: {e}")
            return pd.DataFrame()
    
    def get_all_records(self, limit=1000):
        """Get all water quality records"""
        try:
            query = """
            SELECT r.*, z.zone_name, z.region
            FROM water_quality_records r
            JOIN zones z ON r.zone_id = z.zone_id
            ORDER BY r.recorded_at DESC
            LIMIT %s
            """
            df = pd.read_sql(query, self.connection, params=(limit,))
            return df
        except Error as e:
            print(f" Error getting all records: {e}")
            return pd.DataFrame()
    
    def get_overall_statistics(self):
        """Get overall statistics for all records"""
        try:
            query = """
            SELECT 
                COUNT(*) as total_records,
                COUNT(DISTINCT zone_id) as total_zones,
                SUM(CASE WHEN predicted_potability = 1 THEN 1 ELSE 0 END) as potable_count,
                SUM(CASE WHEN predicted_potability = 0 THEN 1 ELSE 0 END) as non_potable_count,
                AVG(predicted_potability) as avg_potability,
                AVG(prediction_confidence) as avg_confidence,
                AVG(ph) as avg_ph,
                AVG(hardness) as avg_hardness,
                AVG(turbidity) as avg_turbidity,
                COUNT(DISTINCT DATE(recorded_at)) as days_monitored
            FROM water_quality_records
            """
            df = pd.read_sql(query, self.connection)
            return df.iloc[0].to_dict() if not df.empty else {}
        except Error as e:
            print(f" Error getting overall statistics: {e}")
            return {}
    
    def get_zone_statistics(self, zone_id):
        """Get statistics for a zone"""
        try:
            query = """
            SELECT 
                COUNT(*) as total_records,
                AVG(predicted_potability) as avg_potability,
                AVG(prediction_confidence) as avg_confidence,
                AVG(ph) as avg_ph,
                AVG(hardness) as avg_hardness,
                AVG(turbidity) as avg_turbidity
            FROM water_quality_records
            WHERE zone_id = %s
            """
            df = pd.read_sql(query, self.connection, params=(zone_id,))
            return df.iloc[0].to_dict() if not df.empty else {}
        except Error as e:
            print(f" Error getting statistics: {e}")
            return {}
    
    def get_latest_zone_water_data(self, zone_id):
        """Get the latest water quality data for a zone"""
        try:
            query = """
            SELECT ph, hardness, solids, chloramines, sulfate, conductivity,
                   organic_carbon, trihalomethanes, turbidity, predicted_potability, prediction_confidence
            FROM water_quality_records
            WHERE zone_id = %s
            ORDER BY recorded_at DESC
            LIMIT 1
            """
            df = pd.read_sql(query, self.connection, params=(zone_id,))
            if not df.empty:
                row = df.iloc[0]
                return {
                    'ph': row['ph'],
                    'hardness': row['hardness'],
                    'solids': row['solids'],
                    'chloramines': row['chloramines'],
                    'sulfate': row['sulfate'],
                    'conductivity': row['conductivity'],
                    'organic_carbon': row['organic_carbon'],
                    'trihalomethanes': row['trihalomethanes'],
                    'turbidity': row['turbidity'],
                    'predicted_potability': int(row['predicted_potability']) if pd.notna(row['predicted_potability']) else None,
                    'prediction_confidence': row['prediction_confidence'] if pd.notna(row['prediction_confidence']) else None
                }
            return None
        except Error as e:
            print(f" Error getting latest water data: {e}")
            return None
    
    def report_incident(self, zone_id, description, severity='medium'):
        """Report a new incident"""
        try:
            # Convertir zone_id en int Python si nécessaire (pour éviter l'erreur MySQL avec numpy int64)
            zone_id_int = int(zone_id) if zone_id is not None else None
            if zone_id_int is None:
                print(f" Error: zone_id is None")
                return None
            
            cursor = self.connection.cursor()
            query = """
            INSERT INTO incidents (zone_id, description, severity, status)
            VALUES (%s, %s, %s, 'Ouvert')
            """
            cursor.execute(query, (zone_id_int, description, severity))
            self.connection.commit()
            incident_id = cursor.lastrowid
            cursor.close()
            return incident_id
        except Error as e:
            print(f" Error reporting incident: {e}")
            import traceback
            print(traceback.format_exc())
            return None
    
    def get_all_incidents(self):
        """Get all incidents with zone information"""
        try:
            query = """
            SELECT i.*, z.zone_name, z.region
            FROM incidents i
            JOIN zones z ON i.zone_id = z.zone_id
            ORDER BY i.created_at DESC
            """
            df = pd.read_sql(query, self.connection)
            return df.to_dict('records')
        except Error as e:
            print(f" Error getting incidents: {e}")
            return []
    
    def get_zone_incidents(self, zone_id):
        """Get incidents for a specific zone"""
        try:
            query = """
            SELECT i.*, z.zone_name, z.region
            FROM incidents i
            JOIN zones z ON i.zone_id = z.zone_id
            WHERE i.zone_id = %s
            ORDER BY i.created_at DESC
            """
            df = pd.read_sql(query, self.connection, params=(zone_id,))
            return df.to_dict('records')
        except Error as e:
            print(f" Error getting zone incidents: {e}")
            return []
    
    def update_incident_status(self, incident_id, status, resolution=None):
        """Update incident status and resolution"""
        try:
            cursor = self.connection.cursor()
            if resolution:
                query = """
                UPDATE incidents 
                SET status = %s, resolution = %s
                WHERE incident_id = %s
                """
                cursor.execute(query, (status, resolution, incident_id))
            else:
                query = """
                UPDATE incidents 
                SET status = %s
                WHERE incident_id = %s
                """
                cursor.execute(query, (status, incident_id))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f" Error updating incident: {e}")
            return False

