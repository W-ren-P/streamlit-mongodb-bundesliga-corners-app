import pandas as pd
from pymongo import MongoClient, UpdateOne
from pymongo.server_api import ServerApi
import urllib.parse
from datetime import datetime
import time

# MongoDB connection details
##username = "your-username"
##password = "your-password"
##cluster = "cluster0.xxxxx.mongodb.net"
username = "warrenpegg_db_user"
password = "WyiGadjGsUdzM5cu"
cluster = "streamlit-bundesliga-co.rno40lb.mongodb.net"
database_name = "football_db"
collection_name = "corners"

print("🔌 Connecting to MongoDB...")

# URL encode password
encoded_password = urllib.parse.quote_plus(password)
connection_string = f"mongodb+srv://{username}:{encoded_password}@{cluster}/?retryWrites=true&w=majority"

client = MongoClient(connection_string, server_api=ServerApi('1'))
db = client[database_name]
collection = db[collection_name]

print("📂 Reading Parquet file...")
df = pd.read_parquet('WS - BMD - Bundesliga 2024-25 - all games combined.parquet')

# Filter for corners only
print("🔍 Filtering corner kicks...")
df_corners = df[df['Corner'] == "1"].copy()  # Using 'Corner' column based on your data

print(f"✅ Found {len(df_corners)} corner events")

# Convert to dictionary records
records = df_corners.to_dict('records')

# Clear existing data
print("🧹 Clearing old data...")
collection.delete_many({})

# Insert all corners
print(f"⚡ Inserting {len(records)} records...")
result = collection.insert_many(records)

print(f"✅ Done! Inserted {len(result.inserted_ids)} corners")

# Verify
count = collection.count_documents({})
print(f"📈 Total in collection: {count}")

client.close()


