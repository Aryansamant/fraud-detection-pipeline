"""
Train and evaluate fraud detection models
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ml_pipeline.advanced_fraud_model import AdvancedFraudDetector
from data_generation.fake_data_generator import TransactionGenerator

def generate_training_data(n_samples=10000):
    """Generate synthetic training data"""
    print(f"🎲 Generating {n_samples} training samples...")
    
    generator = TransactionGenerator()
    transactions = generator.generate_batch(n_samples, fraud_rate=0.1)
    
    df = pd.DataFrame(transactions)
    print(f"✅ Generated {len(df)} transactions ({df['is_fraud'].sum()} fraudulent)\n")
    
    return df

def train_fraud_models():
    """Main training pipeline"""
    print("🚀 Starting Model Training Pipeline\n")
    print("="*50 + "\n")
    
    # Generate or load data
    df = generate_training_data(10000)
    
    # Initialize detector
    detector = AdvancedFraudDetector()
    
    # Engineer features
    print("🔧 Engineering features...")
    X = detector.engineer_features(df)
    y = df['is_fraud'].astype(int)
    
    print(f"Features shape: {X.shape}")
    print(f"Feature names: {X.columns.tolist()}\n")
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Scale features
    X_train_scaled = detector.scaler.fit_transform(X_train)
    X_test_scaled = detector.scaler.transform(X_test)
    
    # Train models
    detector.train_models(X_train_scaled, y_train, X_test_scaled, y_test)
    
    # Save models
    detector.save_models()
    
    # Feature importance
    if detector.xgb_model:
        print("\n📊 Top 10 Most Important Features (XGBoost):")
        importance = pd.DataFrame({
            'feature': X.columns,
            'importance': detector.xgb_model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        for i, row in importance.head(10).iterrows():
            print(f"  {row['feature']}: {row['importance']:.3f}")
    
    print("\n✅ Training complete!")
    return detector

if __name__ == "__main__":
    detector = train_fraud_models()