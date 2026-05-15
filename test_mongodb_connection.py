#!/usr/bin/env python3
"""
Test MongoDB connection and check database.
"""
import os
import sys

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartrecruit.settings')

import django
django.setup()

from api.db import get_db

def test_connection():
    """Test MongoDB connection."""
    print("=" * 60)
    print("Testing MongoDB Connection")
    print("=" * 60)
    
    try:
        db = get_db()
        print("\n✓ Successfully connected to MongoDB!")
        print(f"  Database name: {db.name}")
        
        # List collections
        collections = db.list_collection_names()
        print(f"\n  Collections found: {len(collections)}")
        for collection in collections:
            count = db[collection].count_documents({})
            print(f"    - {collection}: {count} documents")
        
        # Test write
        test_collection = db.test_connection
        test_collection.insert_one({"test": "connection", "timestamp": "now"})
        test_collection.delete_one({"test": "connection"})
        print("\n✓ Write/Delete test: PASSED")
        
        print("\n" + "=" * 60)
        print("Connection test successful!")
        print("=" * 60)
        return True
        
    except Exception as e:
        print(f"\n✗ Connection failed: {str(e)}")
        print("\nTroubleshooting:")
        print("1. Make sure MongoDB is running")
        print("2. Check your .env file configuration")
        print("3. Verify credentials are correct")
        return False

if __name__ == '__main__':
    success = test_connection()
    sys.exit(0 if success else 1)

