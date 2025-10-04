"""
Fake Data Generator - Creates realistic e-commerce transactions
"""
import random
import json
from datetime import datetime, timedelta
from faker import Faker

# Initialize Faker
fake = Faker()

class TransactionGenerator:
    """Generates fake e-commerce transactions"""
    
    def __init__(self):
        # List of products
        self.products = [
            {"id": 1, "name": "iPhone 14", "category": "Electronics", "price": 999.99},
            {"id": 2, "name": "MacBook Pro", "category": "Electronics", "price": 2499.99},
            {"id": 3, "name": "AirPods", "category": "Electronics", "price": 199.99},
            {"id": 4, "name": "Nike Shoes", "category": "Fashion", "price": 129.99},
            {"id": 5, "name": "Yoga Mat", "category": "Sports", "price": 39.99},
            {"id": 6, "name": "Coffee Maker", "category": "Home", "price": 89.99},
            {"id": 7, "name": "Book", "category": "Education", "price": 19.99},
            {"id": 8, "name": "Watch", "category": "Fashion", "price": 299.99},
            {"id": 9, "name": "Headphones", "category": "Electronics", "price": 149.99},
            {"id": 10, "name": "Laptop Bag", "category": "Accessories", "price": 49.99}
        ]
        
        # Countries for users
        self.countries = ["USA", "UK", "Canada", "Germany", "France", "Japan", "Australia", "Brazil", "India", "Mexico"]
        self.high_risk_countries = ["Nigeria", "Russia", "China", "Vietnam", "Romania"]
        
        # Payment methods
        self.payment_methods = ["credit_card", "debit_card", "paypal", "apple_pay", "google_pay"]
        
        # Device types
        self.device_types = ["mobile", "desktop", "tablet"]
        
    def generate_normal_transaction(self):
        """Generate a normal (non-fraudulent) transaction"""
        product = random.choice(self.products)
        quantity = random.randint(1, 3)
        
        transaction = {
            "transaction_id": fake.uuid4(),
            "user_email": fake.email(),
            "username": fake.user_name(),
            "product_id": product["id"],
            "product_name": product["name"],
            "product_category": product["category"],
            "amount": round(product["price"] * quantity, 2),
            "quantity": quantity,
            "timestamp": datetime.now().isoformat(),
            "country": random.choice(self.countries),
            "payment_method": random.choice(self.payment_methods),
            "device_type": random.choice(self.device_types),
            "ip_address": fake.ipv4(),
            "session_duration": random.randint(30, 600),  # seconds
            "is_fraud": False,
            "fraud_pattern": None
        }
        
        return transaction
    
    def generate_fraud_transaction(self):
        """Generate a fraudulent transaction with suspicious patterns"""
        transaction = self.generate_normal_transaction()
        
        # Choose a fraud pattern
        fraud_patterns = [
            "high_amount",
            "suspicious_country",
            "midnight_purchase",
            "rapid_purchase",
            "unusual_product"
        ]
        
        pattern = random.choice(fraud_patterns)
        
        if pattern == "high_amount":
            # Unusually high purchase amount
            transaction["amount"] = round(random.uniform(3000, 10000), 2)
            transaction["quantity"] = random.randint(10, 50)
            
        elif pattern == "suspicious_country":
            # Purchase from high-risk country
            transaction["country"] = random.choice(self.high_risk_countries)
            transaction["amount"] = round(random.uniform(500, 2000), 2)
            
        elif pattern == "midnight_purchase":
            # Purchase at unusual time (2-4 AM)
            midnight = datetime.now().replace(hour=random.randint(2, 4), minute=random.randint(0, 59))
            transaction["timestamp"] = midnight.isoformat()
            transaction["amount"] = round(random.uniform(1000, 3000), 2)
            
        elif pattern == "rapid_purchase":
            # Very short session with high amount
            transaction["session_duration"] = random.randint(1, 10)
            transaction["amount"] = round(random.uniform(1500, 4000), 2)
            
        elif pattern == "unusual_product":
            # Expensive electronics in bulk
            expensive_product = max(self.products, key=lambda x: x["price"])
            transaction["product_id"] = expensive_product["id"]
            transaction["product_name"] = expensive_product["name"]
            transaction["quantity"] = random.randint(5, 20)
            transaction["amount"] = round(expensive_product["price"] * transaction["quantity"], 2)
        
        transaction["is_fraud"] = True
        transaction["fraud_pattern"] = pattern
        
        return transaction
    
    def generate_batch(self, count=100, fraud_rate=0.05):
        """Generate a batch of transactions"""
        transactions = []
        
        for _ in range(count):
            if random.random() < fraud_rate:
                transactions.append(self.generate_fraud_transaction())
            else:
                transactions.append(self.generate_normal_transaction())
        
        return transactions


# Test the generator
if __name__ == "__main__":
    print("🎲 Testing Transaction Generator...\n")
    
    generator = TransactionGenerator()
    
    # Generate one normal transaction
    normal = generator.generate_normal_transaction()
    print("Normal Transaction:")
    print(json.dumps(normal, indent=2))
    
    print("\n" + "="*50 + "\n")
    
    # Generate one fraud transaction
    fraud = generator.generate_fraud_transaction()
    print("Fraud Transaction:")
    print(json.dumps(fraud, indent=2))
    
    print("\n" + "="*50 + "\n")
    
    # Generate batch
    batch = generator.generate_batch(10, fraud_rate=0.3)
    fraud_count = sum(1 for t in batch if t["is_fraud"])
    print(f"Generated batch: {len(batch)} transactions, {fraud_count} fraudulent")