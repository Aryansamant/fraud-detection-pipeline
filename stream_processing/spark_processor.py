"""
Spark Streaming Processor for Real-time Analytics
Processes high-volume transaction streams
"""
from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.types import *
import json
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.db_manager import PostgresManager

class SparkStreamProcessor:
    """Process transactions using Spark Structured Streaming"""
    
    def __init__(self):
        # Initialize Spark
        self.spark = SparkSession.builder \
            .appName("FraudDetectionStreaming") \
            .config("spark.sql.adaptive.enabled", "true") \
            .config("spark.sql.adaptive.coalescePartitions.enabled", "true") \
            .getOrCreate()
        
        self.spark.sparkContext.setLogLevel("WARN")
        
        # Database connection
        self.pg_manager = PostgresManager()
        
        # Define schema for transactions
        self.transaction_schema = StructType([
            StructField("transaction_id", StringType(), True),
            StructField("user_email", StringType(), True),
            StructField("amount", DoubleType(), True),
            StructField("timestamp", StringType(), True),
            StructField("country", StringType(), True),
            StructField("device_type", StringType(), True),
            StructField("is_fraud", BooleanType(), True),
            StructField("fraud_score", DoubleType(), True)
        ])
    
    def process_batch(self, df, epoch_id):
        """Process each micro-batch"""
        print(f"Processing batch {epoch_id} with {df.count()} records")
        
        # Convert to Pandas for database insertion
        if not df.isEmpty():
            pandas_df = df.toPandas()
            
            for _, row in pandas_df.iterrows():
                transaction = row.to_dict()
                self.pg_manager.insert_transaction(transaction)
            
            print(f"✅ Batch {epoch_id} saved to database")
    
    def start_streaming(self, input_path="data/streaming/", checkpoint_path="checkpoints/"):
        """Start Spark streaming job"""
        print("⚡ Starting Spark Streaming...")
        
        # Read streaming data from files (simulating Kafka)
        df = self.spark \
            .readStream \
            .option("maxFilesPerTrigger", 1) \
            .schema(self.transaction_schema) \
            .json(input_path)
        
        # Real-time analytics
        analytics = df \
            .withWatermark("timestamp", "1 minute") \
            .groupBy(
                window(col("timestamp"), "1 minute"),
                "is_fraud"
            ) \
            .agg(
                count("*").alias("count"),
                avg("amount").alias("avg_amount"),
                max("amount").alias("max_amount")
            )
        
        # Write analytics to console
        query_console = analytics \
            .writeStream \
            .outputMode("complete") \
            .format("console") \
            .option("truncate", False) \
            .trigger(processingTime="10 seconds") \
            .start()
        
        # Write to database
        query_db = df \
            .writeStream \
            .foreachBatch(self.process_batch) \
            .outputMode("append") \
            .trigger(processingTime="5 seconds") \
            .option("checkpointLocation", checkpoint_path) \
            .start()
        
        # Wait for termination
        try:
            query_console.awaitTermination()
        except KeyboardInterrupt:
            print("\n⏹️ Stopping Spark streaming...")
            query_console.stop()
            query_db.stop()
            self.spark.stop()

def simulate_streaming_data():
    """Generate streaming data files for Spark"""
    import time
    import json
    from data_generation.fake_data_generator import TransactionGenerator
    
    os.makedirs("data/streaming/", exist_ok=True)
    generator = TransactionGenerator()
    
    print("📝 Generating streaming data files...")
    
    for i in range(100):
        # Generate batch of transactions
        transactions = generator.generate_batch(10)
        
        # Save to file (simulating stream)
        filename = f"data/streaming/batch_{i}.json"
        with open(filename, 'w') as f:
            for trans in transactions:
                f.write(json.dumps(trans) + "\n")
        
        print(f"Generated batch {i}")
        time.sleep(2)  # Generate new batch every 2 seconds

if __name__ == "__main__":
    processor = SparkStreamProcessor()
    processor.start_streaming()