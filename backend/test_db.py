# test_db.py
from app.database import engine

try:
    # Try connecting to the database directly
    connection = engine.connect()
    print("🎉 Success! Connection to PostgreSQL database established smoothly.")
    connection.close()
except Exception as e:
    print("❌ Connection failed. Check your password or check if PostgreSQL service is running.")
    print(f"Error details: {e}")