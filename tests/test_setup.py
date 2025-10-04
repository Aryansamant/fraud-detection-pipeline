"""Test if everything is installed correctly"""

print("🔍 Testing your setup...\n")

# Test imports
try:
    import pandas
    print("✅ Pandas works!")
except:
    print("❌ Pandas not installed")

try:
    import sklearn
    print("✅ Scikit-learn works!")
except:
    print("❌ Scikit-learn not installed")

try:
    import fastapi
    print("✅ FastAPI works!")
except:
    print("❌ FastAPI not installed")

# Test Docker
import subprocess
result = subprocess.run(['docker', 'ps'], capture_output=True, text=True)
if 'CONTAINER' in result.stdout:
    print("✅ Docker is running!")
    if 'fraud_postgres' in result.stdout:
        print("✅ PostgreSQL container running!")
    if 'fraud_kafka' in result.stdout:
        print("✅ Kafka container running!")
else:
    print("❌ Docker not running")

print("\n🎉 Setup complete! Ready to build!")