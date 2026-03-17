# test_connection.py
from pymongo import MongoClient
from pymongo.server_api import ServerApi
import urllib.parse

# Your connection string (with password replaced)
##uri = "mongodb+srv://YOUR_USERNAME:YOUR_PASSWORD@YOUR_CLUSTER.mongodb.net/?retryWrites=true&w=majority"
uri = "mongodb+srv://warrenpegg_db_user:WyiGadjGsUdzM5cu@streamlit-bundesliga-co.rno40lb.mongodb.net/?retryWrites=true&w=majority"

# Create client and ping
client = MongoClient(uri, server_api=ServerApi('1'))
try:
    client.admin.command('ping')
    print("✅ Successfully connected to MongoDB!")
except Exception as e:
    print(f"❌ Connection failed: {e}")

