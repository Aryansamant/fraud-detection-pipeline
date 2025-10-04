"""
FastAPI Application - REST API for fraud detection
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.db_manager import PostgresManager, MongoManager

# CORRECTED: Import AdvancedFraudDetector with fallback
try:
    from ml_pipeline.advanced_fraud_model import AdvancedFraudDetector
    print("✅ Using AdvancedFraudDetector")
    USE_ADVANCED = True
except ImportError:
    print("⚠️ AdvancedFraudDetector not available, using basic FraudDetector")
    from ml_pipeline.fraud_detector import FraudDetector
    USE_ADVANCED = False

# Initialize FastAPI
app = FastAPI(
    title="Fraud Detection API",
    description="Real-time fraud detection system",
    version="1.0.0"
)

# Enable CORS (for frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
pg_manager = PostgresManager()
mongo_manager = MongoManager()

# CORRECTED: Initialize fraud detector based on availability
if USE_ADVANCED:
    fraud_detector = AdvancedFraudDetector()
    try:
        fraud_detector.load_models()
        print("✅ Advanced models loaded")
    except:
        print("⚠️ No pre-trained models, using rule-based prediction")
else:
    fraud_detector = FraudDetector()

# Pydantic models for request/response
class Transaction(BaseModel):
    user_email: str = Field(..., example="user@example.com")
    amount: float = Field(..., gt=0, example=99.99)
    product_name: str = Field(..., example="iPhone 14")
    country: str = Field(default="USA", example="USA")
    payment_method: str = Field(default="credit_card", example="credit_card")
    device_type: str = Field(default="desktop", example="mobile")

class TransactionResponse(BaseModel):
    transaction_id: str
    fraud_score: float
    is_fraud: bool
    message: str

class StatsResponse(BaseModel):
    total_transactions: int
    total_revenue: float
    fraud_count: int
    fraud_rate: float
    avg_transaction: float

# API Endpoints

@app.get("/")
def root():
    """Welcome endpoint"""
    return {
        "message": "🚨 Fraud Detection API",
        "version": "1.0.0",
        "status": "running",
        "model_type": "advanced" if USE_ADVANCED else "basic",
        "endpoints": [
            "/docs - API documentation",
            "/health - Health check",
            "/predict - Predict fraud",
            "/stats - Get statistics",
            "/transactions/recent - Recent transactions"
        ]
    }

@app.get("/health")
def health_check():
    """Check system health"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "postgres": "connected" if pg_manager.connection else "disconnected",
            "mongodb": "connected" if mongo_manager.client else "disconnected",
            "ml_model": "advanced" if USE_ADVANCED else "basic"
        }
    }

@app.post("/predict", response_model=TransactionResponse)
def predict_fraud(transaction: Transaction):
    """Predict if transaction is fraudulent"""
    try:
        # Create transaction dict
        trans_dict = {
            "transaction_id": f"api_{datetime.now().timestamp()}",
            "user_email": transaction.user_email,
            "amount": transaction.amount,
            "product_name": transaction.product_name,
            "country": transaction.country,
            "payment_method": transaction.payment_method,
            "device_type": transaction.device_type,
            "timestamp": datetime.now().isoformat()
        }
        
        # Predict fraud
        fraud_score = fraud_detector.predict(trans_dict)
        is_fraud = fraud_score > 0.5
        
        # Save to database
        trans_dict['fraud_score'] = fraud_score
        trans_dict['is_fraud'] = is_fraud
        trans_dict['product_id'] = 1  # Default product ID
        
        # Save to PostgreSQL
        try:
            pg_manager.insert_transaction(trans_dict)
        except Exception as e:
            print(f"Warning: Could not save to PostgreSQL: {e}")
        
        # Log to MongoDB
        try:
            mongo_manager.insert_event({
                "user_email": transaction.user_email,
                "event_type": "api_prediction",
                "fraud_score": fraud_score,
                "timestamp": datetime.now(),
                "details": trans_dict
            })
        except Exception as e:
            print(f"Warning: Could not save to MongoDB: {e}")
        
        return TransactionResponse(
            transaction_id=trans_dict['transaction_id'],
            fraud_score=fraud_score,
            is_fraud=is_fraud,
            message="🚨 Fraudulent transaction detected!" if is_fraud else "✅ Transaction appears legitimate"
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats", response_model=StatsResponse)
def get_statistics():
    """Get current statistics"""
    try:
        stats = pg_manager.get_stats()
        
        if not stats:
            return StatsResponse(
                total_transactions=0,
                total_revenue=0,
                fraud_count=0,
                fraud_rate=0,
                avg_transaction=0
            )
        
        total = stats['total_transactions'] or 0
        fraud_count = stats['fraud_count'] or 0
        
        return StatsResponse(
            total_transactions=total,
            total_revenue=float(stats['total_revenue'] or 0),
            fraud_count=fraud_count,
            fraud_rate=(fraud_count / total * 100) if total > 0 else 0,
            avg_transaction=float(stats['avg_amount'] or 0)
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/transactions/recent")
def get_recent_transactions(limit: int = 10):
    """Get recent transactions"""
    try:
        cursor = pg_manager.connection.cursor()
        cursor.execute("""
            SELECT 
                transaction_id,
                user_id,
                amount,
                is_fraud,
                fraud_score,
                created_at
            FROM fact_transactions
            ORDER BY created_at DESC
            LIMIT %s
        """, (limit,))
        
        transactions = []
        for row in cursor.fetchall():
            transactions.append({
                "transaction_id": row[0],
                "user_id": row[1],
                "amount": float(row[2]),
                "is_fraud": row[3],
                "fraud_score": row[4],
                "created_at": row[5].isoformat() if row[5] else None
            })
        
        return {
            "count": len(transactions),
            "transactions": transactions
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/users/{email}/events")
def get_user_events(email: str, limit: int = 10):
    """Get user's recent events from MongoDB"""
    try:
        events = mongo_manager.get_user_events(email, limit)
        
        # Clean up MongoDB ObjectId for JSON serialization
        clean_events = []
        for event in events:
            if '_id' in event:
                event['_id'] = str(event['_id'])
            if 'timestamp' in event and hasattr(event['timestamp'], 'isoformat'):
                event['timestamp'] = event['timestamp'].isoformat()
            clean_events.append(event)
        
        return {
            "user": email,
            "count": len(clean_events),
            "events": clean_events
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/model/info")
def get_model_info():
    """Get information about the current model"""
    model_info = {
        "model_type": "advanced" if USE_ADVANCED else "basic",
        "features_used": []
    }
    
    if USE_ADVANCED:
        model_info["features_used"] = [
            "amount", "amount_log", "hour", "day_of_week", 
            "is_weekend", "is_night", "is_high_risk_country",
            "is_mobile", "amount_hour_interaction"
        ]
        if hasattr(fraud_detector, 'model_metrics'):
            model_info["metrics"] = fraud_detector.model_metrics
    else:
        model_info["features_used"] = [
            "amount", "hour", "country_risk", "device_type"
        ]
    
    return model_info

if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*50)
    print("🚀 Starting Fraud Detection API")
    print("="*50 + "\n")
    
    # Run without reload to avoid warning
    uvicorn.run(app, host="0.0.0.0", port=8000)