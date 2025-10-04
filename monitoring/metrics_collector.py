"""
Prometheus Metrics Collector for Monitoring
"""
from prometheus_client import Counter, Histogram, Gauge, start_http_server
import time
from datetime import datetime

# Define metrics
transaction_counter = Counter(
    'transactions_total', 
    'Total number of transactions processed',
    ['status', 'fraud']
)

transaction_amount = Histogram(
    'transaction_amount_dollars',
    'Transaction amounts in dollars',
    buckets=(10, 50, 100, 500, 1000, 5000, 10000)
)

fraud_rate_gauge = Gauge(
    'fraud_rate_percentage',
    'Current fraud rate percentage'
)

processing_time = Histogram(
    'transaction_processing_seconds',
    'Time to process transaction'
)

active_users = Gauge(
    'active_users_count',
    'Number of active users'
)

model_accuracy = Gauge(
    'model_accuracy_percentage',
    'Current model accuracy'
)

class MetricsCollector:
    """Collect and expose metrics for Prometheus"""
    
    def __init__(self, port=8001):
        self.port = port
        self.total_transactions = 0
        self.fraud_transactions = 0
        
    def start_metrics_server(self):
        """Start Prometheus metrics server"""
        start_http_server(self.port)
        print(f"📊 Metrics server started on port {self.port}")
        print(f"View metrics at: http://localhost:{self.port}")
    
    def record_transaction(self, amount, is_fraud, processing_seconds):
        """Record transaction metrics"""
        self.total_transactions += 1
        
        if is_fraud:
            self.fraud_transactions += 1
            transaction_counter.labels(status='processed', fraud='yes').inc()
        else:
            transaction_counter.labels(status='processed', fraud='no').inc()
        
        transaction_amount.observe(amount)
        processing_time.observe(processing_seconds)
        
        # Update fraud rate
        if self.total_transactions > 0:
            rate = (self.fraud_transactions / self.total_transactions) * 100
            fraud_rate_gauge.set(rate)
    
    def update_active_users(self, count):
        """Update active users metric"""
        active_users.set(count)
    
    def update_model_accuracy(self, accuracy):
        """Update model accuracy metric"""
        model_accuracy.set(accuracy * 100)

# Singleton instance
metrics_collector = MetricsCollector()

if __name__ == "__main__":
    # Start metrics server
    collector = MetricsCollector()
    collector.start_metrics_server()
    
    # Simulate some metrics
    import random
    print("\n🎯 Simulating metrics (Ctrl+C to stop)...")
    
    try:
        while True:
            # Simulate transaction
            amount = random.uniform(10, 1000)
            is_fraud = random.random() < 0.1
            proc_time = random.uniform(0.01, 0.5)
            
            collector.record_transaction(amount, is_fraud, proc_time)
            collector.update_active_users(random.randint(50, 200))
            collector.update_model_accuracy(random.uniform(0.85, 0.98))
            
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n✅ Metrics collection stopped")