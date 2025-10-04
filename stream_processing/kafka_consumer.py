"""
Kafka Consumer - Processes transactions from Kafka
Detects fraud and saves to databases
"""
import json
import sys
import os
from datetime import datetime
from kafka import KafkaConsumer
from kafka.errors import NoBrokersAvailable

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.db_manager import PostgresManager, MongoManager
from ml_pipeline.fraud_detector import FraudDetector

class FraudStreamConsumer:
    """Consumes and processes transactions from Kafka"""
    
    def __init__(self, bootstrap_servers='localhost:9092'):
        self.consumer = None
        self.bootstrap_servers = bootstrap_servers
        self.pg_manager = PostgresManager()
        self.mongo_manager = MongoManager()
        self.fraud_detector = FraudDetector()
        self.connect()
    
    def connect(self):
        """Connect to Kafka"""
        try:
            self.consumer = KafkaConsumer(
                'transactions',
                bootstrap_servers=[self.bootstrap_servers],
                auto_offset_reset='latest',  # Start from latest message
                enable_auto_commit=True,
                group_id='fraud-detection-group',
                value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                key_deserializer=lambda x: x.decode('utf-8') if x else None
            )
            print(f"✅ Consumer connected to Kafka at {self.bootstrap_servers}")
        except NoBrokersAvailable:
            print(f"❌ No Kafka broker available at {self.bootstrap_servers}")
            exit(1)
    
    def process_transaction(self, transaction):
        """Process a single transaction"""
        try:
            # 1. Detect fraud (using our ML model)
            fraud_score = self.fraud_detector.predict(transaction)
            transaction['fraud_score'] = fraud_score
            transaction['is_fraud'] = fraud_score > 0.5
            
            # 2. Save to PostgreSQL (data warehouse)
            self.pg_manager.insert_transaction(transaction)
            
            # 3. Save to MongoDB (for real-time analytics)
            event = {
                "user_email": transaction['user_email'],
                "event_type": "transaction",
                "amount": transaction['amount'],
                "fraud_score": fraud_score,
                "timestamp": datetime.now(),
                "details": transaction
            }
            self.mongo_manager.insert_event(event)
            
            # 4. Alert if fraud detected
            if transaction['is_fraud']:
                print(f"🚨 FRAUD ALERT! Score: {fraud_score:.2f} - User: {transaction['user_email']} - Amount: ${transaction['amount']}")
            
            return True
        except Exception as e:
            print(f"❌ Error processing transaction: {e}")
            return False
    
    def start_consuming(self):
        """Start consuming messages"""
        print("👂 Listening for transactions...")
        print("Press Ctrl+C to stop\n")
        
        count = 0
        fraud_count = 0
        
        try:
            for message in self.consumer:
                transaction = message.value
                count += 1
                
                # Process transaction
                if self.process_transaction(transaction):
                    if transaction.get('is_fraud'):
                        fraud_count += 1
                    
                    # Print progress
                    print(f"[{count}] Processed: {transaction['user_email']} - ${transaction['amount']:.2f}")
                    
                    # Print stats every 10 transactions
                    if count % 10 == 0:
                        fraud_rate = (fraud_count / count) * 100
                        print(f"\n📊 Stats: {count} processed, {fraud_count} frauds ({fraud_rate:.1f}%)\n")
        
        except KeyboardInterrupt:
            print("\n⏹️ Stopping consumer...")
        finally:
            self.consumer.close()
            print(f"\n📈 Total processed: {count} transactions")
            print(f"🚨 Frauds detected: {fraud_count}")

if __name__ == "__main__":
    consumer = FraudStreamConsumer()
    consumer.start_consuming()