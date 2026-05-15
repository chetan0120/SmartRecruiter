#!/usr/bin/env python3
"""
Script to seed MongoDB with sample data.
Run this after starting MongoDB.
"""
import json
import sys
import os

# Add backend to path for Django settings
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartrecruit.settings')

import django
django.setup()

from api.db import get_db
from django.conf import settings

def load_seed_data():
    """Load seed data from JSON file."""
    with open('seed_data.json', 'r') as f:
        return json.load(f)

def seed_mongodb():
    """Seed MongoDB with sample data."""
    try:
        # Get database connection using Django settings
        db = get_db()
        print(f"Connected to database: {db.name}")
        
        # Load seed data
        seed_data = load_seed_data()
        
        # Insert job descriptions
        if 'job_descriptions' in seed_data:
            jds_collection = db.job_descriptions
            existing_count = jds_collection.count_documents({})
            if existing_count > 0:
                print(f"Found {existing_count} existing job descriptions. Clearing...")
                jds_collection.delete_many({})
            jds_collection.insert_many(seed_data['job_descriptions'])
            print(f"Inserted {len(seed_data['job_descriptions'])} job descriptions")
        
        # Insert candidates
        if 'candidates' in seed_data:
            candidates_collection = db.candidates
            existing_count = candidates_collection.count_documents({})
            if existing_count > 0:
                print(f"Found {existing_count} existing candidates. Clearing...")
                candidates_collection.delete_many({})
            candidates_collection.insert_many(seed_data['candidates'])
            print(f"Inserted {len(seed_data['candidates'])} candidates")
        
        # Insert recruiters
        if 'recruiters' in seed_data:
            recruiters_collection = db.recruiters
            existing_count = recruiters_collection.count_documents({})
            if existing_count > 0:
                print(f"Found {existing_count} existing recruiters. Clearing...")
                recruiters_collection.delete_many({})
            recruiters_collection.insert_many(seed_data['recruiters'])
            print(f"Inserted {len(seed_data['recruiters'])} recruiters")
        
        print("\nMongoDB seeded successfully!")
        return True
        
    except Exception as e:
        print(f"Error seeding MongoDB: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    print("Seeding MongoDB...")
    success = seed_mongodb()
    sys.exit(0 if success else 1)

