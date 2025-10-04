"""
Kafka Producer - Sends fake transactions to Kafka
This simulates real-time data streaming
"""
import json
import time
import random
from datetime import datetime
from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import our data generator
from data_generation.fake_data_generator import TransactionGenerator

class FraudStreamProducer:
    """Produces fake transactions to Kafka"""
    
    def __init__(self, bootstrap_servers='localhost:9092'):
        """Initialize Kafka producer"""
        self.producer = None
        self.bootstrap_servers = bootstrap_servers
        self.transaction_generator = TransactionGenerator()
        self.connect()
    
    def connect(self):
        """Connect to Kafka"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=[self.bootstrap_servers],
                value_serializer=lambda x: json.dumps(x).encode('utf-8'),
                key_serializer=lambda x: x.encode('utf-8') if x else None
            )
            print(f"✅ Connected to Kafka broker at {self.bootstrap_servers}")
        except NoBrokersAvailable:
            print(f"❌ No Kafka broker available at {self.bootstrap_servers}")
            print("Make sure Kafka is running: docker-compose up -d")
            exit(1)
        except Exception as e:
            print(f"❌ Error connecting to Kafka: {e}")
            print("Troubleshooting:")
            print("1. Check Docker is running: docker ps")
            print("2. Check Kafka container: docker ps | grep kafka")
            print("3. Restart containers: docker-compose restart")
            exit(1)
    
    def produce_transaction(self, topic='transactions'):
        """Send a single transaction to Kafka"""
        # Generate transaction (5% fraud rate)
        if random.random() < 0.05:
            transaction = self.transaction_generator.generate_fraud_transaction()
        else:
            transaction = self.transaction_generator.generate_normal_transaction()
        
        # Send to Kafka
        key = transaction['user_email']  # Use email as key for partitioning
        self.producer.send(topic, key=key, value=transaction)
        
        return transaction
    
    def start_streaming(self, transactions_per_second=1, duration_seconds=None):
        """Start continuous streaming"""
        print(f"🚀 Starting to stream {transactions_per_second} transactions/second")
        print("Press Ctrl+C to stop\n")
        
        count = 0
        start_time = time.time()
        
        try:
            while True:
                # Check duration
                if duration_seconds and (time.time() - start_time) > duration_seconds:
                    break
                
                # Send transaction
                transaction = self.produce_transaction()
                count += 1
                
                # Print progress
                fraud_indicator = "🚨 FRAUD" if transaction['is_fraud'] else "✅ Normal"
                amount = transaction['amount']
                email = transaction['user_email']
                product = transaction.get('product_name', 'Unknown')
                
                print(f"[{count}] {fraud_indicator} - ${amount:.2f} - {email[:20]}... - {product}")
                
                # Control rate
                time.sleep(1 / transactions_per_second)
                
                # Flush every 10 transactions
                if count % 10 == 0:
                    self.producer.flush()
                    print(f"\n📊 Sent {count} transactions so far...\n")
        
        except KeyboardInterrupt:
            print("\n⏹️ Stopping producer...")
        except Exception as e:
            print(f"\n❌ Error: {e}")
        finally:
            if self.producer:
                self.producer.flush()
                self.producer.close()
            
            print(f"\n📈 Summary:")
            print(f"   Total transactions sent: {count}")
            if count > 0:
                elapsed = time.time() - start_time
                print(f"   Time elapsed: {elapsed:.1f} seconds")
                print(f"   Average rate: {count/elapsed:.2f} transactions/second")


if __name__ == "__main__":
    print("🚀 Kafka Transaction Producer")
    print("="*50)
    
    # Create producer
    producer = FraudStreamProducer()
    
    # Stream transactions (2 per second)
    producer.start_streaming(
        transactions_per_second=2,
        duration_seconds=None  # Run forever until Ctrl+C
    )