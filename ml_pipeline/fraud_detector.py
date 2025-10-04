"""
Simple Fraud Detection Model
Uses rules + basic ML for fraud detection
"""
import pickle
import numpy as np
from datetime import datetime
import os

class FraudDetector:
    """Simple fraud detection using rules and patterns"""
    
    def __init__(self):
        self.high_risk_countries = ['Nigeria', 'Russia', 'China', 'Vietnam']
        self.suspicious_amount_threshold = 2000
        self.velocity_threshold = 5  # Max transactions per hour
        self.user_history = {}  # Track user behavior
    
    def extract_features(self, transaction):
        """Extract features from transaction"""
        features = {}
        
        # Amount features
        amount = transaction.get('amount', 0)
        features['amount'] = amount
        features['is_high_amount'] = amount > self.suspicious_amount_threshold
        
        # Time features
        timestamp = datetime.fromisoformat(transaction.get('timestamp', datetime.now().isoformat()))
        features['hour'] = timestamp.hour
        features['is_night'] = timestamp.hour < 6 or timestamp.hour > 22
        features['is_weekend'] = timestamp.weekday() >= 5
        
        # Location features
        country = transaction.get('country', 'Unknown')
        features['is_high_risk_country'] = country in self.high_risk_countries
        
        # Device features
        device = transaction.get('device_type', 'unknown')
        features['is_mobile'] = device == 'mobile'
        
        # User velocity (transactions frequency)
        user_email = transaction.get('user_email', '')
        features['velocity_score'] = self.calculate_velocity(user_email)
        
        return features
    
    def calculate_velocity(self, user_email):
        """Calculate user transaction velocity"""
        now = datetime.now()
        
        # Initialize user history if new
        if user_email not in self.user_history:
            self.user_history[user_email] = []
        
        # Add current transaction
        self.user_history[user_email].append(now)
        
        # Keep only last hour
        one_hour_ago = now.timestamp() - 3600
        self.user_history[user_email] = [
            t for t in self.user_history[user_email] 
            if t.timestamp() > one_hour_ago
        ]
        
        return len(self.user_history[user_email])
    
    def predict(self, transaction):
        """Predict fraud probability (0-1)"""
        features = self.extract_features(transaction)
        
        # Start with base score
        fraud_score = 0.0
        
        # Rule-based scoring
        if features['is_high_amount']:
            fraud_score += 0.3
        
        if features['is_night']:
            fraud_score += 0.2
        
        if features['is_high_risk_country']:
            fraud_score += 0.3
        
        if features['velocity_score'] > self.velocity_threshold:
            fraud_score += 0.4
        
        if features['is_weekend'] and features['is_high_amount']:
            fraud_score += 0.2
        
        # Cap at 1.0
        fraud_score = min(fraud_score, 1.0)
        
        # Override: If transaction is marked as fraud in data
        if transaction.get('is_fraud', False):
            fraud_score = max(fraud_score, 0.7)
        
        return fraud_score
    
    def train(self, transactions_df):
        """Train on historical data (placeholder for real ML)"""
        # In real implementation, you'd train an actual model here
        print(f"Training on {len(transactions_df)} transactions...")
        # Calculate statistics, patterns, etc.
        return self
    
    def save_model(self, filepath='models/saved/fraud_model.pkl'):
        """Save model to disk"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'wb') as f:
            pickle.dump(self, f)
        print(f"✅ Model saved to {filepath}")
    
    def load_model(self, filepath='models/saved/fraud_model.pkl'):
        """Load model from disk"""
        if os.path.exists(filepath):
            with open(filepath, 'rb') as f:
                loaded = pickle.load(f)
                self.__dict__.update(loaded.__dict__)
            print(f"✅ Model loaded from {filepath}")
        else:
            print(f"❌ No model found at {filepath}")

# Test the detector
if __name__ == "__main__":
    detector = FraudDetector()
    
    # Test transactions
    test_cases = [
        {
            "amount": 50,
            "country": "USA",
            "timestamp": datetime.now().isoformat(),
            "device_type": "desktop",
            "user_email": "normal@example.com"
        },
        {
            "amount": 5000,  # High amount
            "country": "Nigeria",  # High risk country
            "timestamp": datetime.now().replace(hour=3).isoformat(),  # Night time
            "device_type": "mobile",
            "user_email": "suspicious@example.com"
        }
    ]
    
    print("🧪 Testing Fraud Detector:\n")
    for i, transaction in enumerate(test_cases, 1):
        score = detector.predict(transaction)
        risk_level = "🚨 HIGH RISK" if score > 0.5 else "✅ Low Risk"
        print(f"Test {i}: Score = {score:.2f} - {risk_level}")
        print(f"  Amount: ${transaction['amount']}")
        print(f"  Country: {transaction['country']}\n")