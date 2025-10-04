"""
Database Manager - Handles all database connections
"""
import os
import psycopg2
from psycopg2.extras import RealDictCursor
import pymongo
from datetime import datetime
from dotenv import load_dotenv
import pandas as pd

# Load environment variables
load_dotenv()

class PostgresManager:
    """Manages PostgreSQL connections and operations"""
    
    def __init__(self):
        self.connection = None
        self.connect()
    
    def connect(self):
        """Create connection to PostgreSQL"""
        try:
            self.connection = psycopg2.connect(
                host=os.getenv('POSTGRES_HOST', 'localhost'),
                port=os.getenv('POSTGRES_PORT', 5432),
                database=os.getenv('POSTGRES_DB', 'fraud_detection'),
                user=os.getenv('POSTGRES_USER', 'fraud_admin'),
                password=os.getenv('POSTGRES_PASSWORD', 'supersecret123')
            )
            print("✅ Connected to PostgreSQL!")
        except Exception as e:
            print(f"❌ PostgreSQL connection failed: {e}")
    
    def create_tables(self):
        """Create all tables from schema file"""
        try:
            with open('data_warehouse/schemas/create_tables.sql', 'r') as f:
                sql = f.read()
            
            cursor = self.connection.cursor()
            cursor.execute(sql)
            self.connection.commit()
            print("✅ Tables created successfully!")
        except Exception as e:
            print(f"❌ Error creating tables: {e}")
            self.connection.rollback()
    
    def insert_transaction(self, transaction_data):
        """Insert a single transaction"""
        try:
            cursor = self.connection.cursor()
            
            # First, insert or get user
            cursor.execute("""
                INSERT INTO dim_users (email, username, country)
                VALUES (%s, %s, %s)
                ON CONFLICT (email) DO UPDATE SET updated_at = CURRENT_TIMESTAMP
                RETURNING user_id
            """, (
                transaction_data['user_email'],
                transaction_data.get('username', 'User'),
                transaction_data.get('country', 'Unknown')
            ))
            user_id = cursor.fetchone()[0]
            
            # Insert time dimension
            timestamp = datetime.fromisoformat(transaction_data['timestamp'])
            cursor.execute("""
                INSERT INTO dim_time (timestamp, hour, day, month, year, day_of_week, is_weekend)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING time_id
            """, (
                timestamp,
                timestamp.hour,
                timestamp.day,
                timestamp.month,
                timestamp.year,
                timestamp.weekday(),
                timestamp.weekday() >= 5
            ))
            time_id = cursor.fetchone()[0]
            
            # Insert transaction
            cursor.execute("""
                INSERT INTO fact_transactions 
                (transaction_id, user_id, product_id, time_id, amount, payment_method, device_type, ip_address, is_fraud, fraud_score)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                transaction_data['transaction_id'],
                user_id,
                transaction_data.get('product_id', 1),
                time_id,
                transaction_data['amount'],
                transaction_data.get('payment_method', 'credit_card'),
                transaction_data.get('device_type', 'unknown'),
                transaction_data.get('ip_address', '0.0.0.0'),
                transaction_data.get('is_fraud', False),
                transaction_data.get('fraud_score', 0.0)
            ))
            
            self.connection.commit()
            return True
        except Exception as e:
            print(f"❌ Error inserting transaction: {e}")
            self.connection.rollback()
            return False
    
    def get_stats(self):
        """Get current statistics"""
        cursor = self.connection.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT 
                COUNT(*) as total_transactions,
                SUM(amount) as total_revenue,
                AVG(amount) as avg_amount,
                SUM(CASE WHEN is_fraud THEN 1 ELSE 0 END) as fraud_count
            FROM fact_transactions
        """)
        return cursor.fetchone()


class MongoManager:
    """Manages MongoDB connections for unstructured data"""
    
    def __init__(self):
        self.client = None
        self.db = None
        self.connect()
    
    def connect(self):
        """Connect to MongoDB"""
        try:
            self.client = pymongo.MongoClient(
                host=os.getenv('MONGO_HOST', 'localhost'),
                port=int(os.getenv('MONGO_PORT', 27017)),
                username=os.getenv('MONGO_USER', 'mongo_admin'),
                password=os.getenv('MONGO_PASSWORD', 'mongosecret123')
            )
            self.db = self.client[os.getenv('MONGO_DB', 'fraud_detection')]
            print("✅ Connected to MongoDB!")
        except Exception as e:
            print(f"❌ MongoDB connection failed: {e}")
    
    def insert_event(self, event_data):
        """Insert user event/session data"""
        try:
            collection = self.db.user_events
            collection.insert_one(event_data)
            return True
        except Exception as e:
            print(f"❌ Error inserting to MongoDB: {e}")
            return False
    
    def get_user_events(self, user_email, limit=10):
        """Get recent events for a user"""
        collection = self.db.user_events
        return list(collection.find(
            {"user_email": user_email}
        ).sort("timestamp", -1).limit(limit))


# Test the connections
if __name__ == "__main__":
    print("🔍 Testing database connections...\n")
    
    # Test PostgreSQL
    pg = PostgresManager()
    pg.create_tables()
    
    # Test MongoDB  
    mongo = MongoManager()
    
    # Insert test data
    test_transaction = {
        "transaction_id": "test_123",
        "user_email": "test@example.com",
        "amount": 99.99,
        "timestamp": datetime.now().isoformat(),
        "product_id": 1,
        "is_fraud": False
    }
    
    if pg.insert_transaction(test_transaction):
        print("✅ Test transaction inserted to PostgreSQL!")
    
    if mongo.insert_event(test_transaction):
        print("✅ Test event inserted to MongoDB!")
    
    # Get stats
    stats = pg.get_stats()
    print(f"\n📊 Current Stats: {stats}")