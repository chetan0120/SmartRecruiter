#!/usr/bin/env python3
"""
Connect to MongoDB and seed the database.
Works with local MongoDB or MongoDB Atlas.
"""
import json
import sys
import os
from pymongo import MongoClient
from urllib.parse import quote_plus

def load_env():
    """Load environment variables from .env file."""
    env_vars = {}
    env_file = os.path.join('backend', '.env')
    
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    
    return env_vars

def connect_mongodb():
    """Connect to MongoDB."""
    env_vars = load_env()
    
    # Get connection details
    host = env_vars.get('MONGODB_HOST', 'localhost')
    port = int(env_vars.get('MONGODB_PORT', 27017))
    db_name = env_vars.get('MONGODB_DB', 'smartrecruit')
    user = env_vars.get('MONGODB_USER', '')
    password = env_vars.get('MONGODB_PASSWORD', '')
    connection_string = env_vars.get('MONGODB_CONNECTION_STRING', '')
    
    # Ask user for database name if they want to use a different one
    print("\nCurrent database name:", db_name)
    custom_db = input("Enter database name (or press Enter to use current): ").strip()
    if custom_db:
        db_name = custom_db
        print(f"Using database: {db_name}")
    
    print("=" * 60)
    print("Connecting to MongoDB")
    print("=" * 60)
    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"Database: {db_name}")
    
    try:
        if connection_string:
            # Use connection string (MongoDB Atlas)
            print("Using connection string...")
            client = MongoClient(connection_string)
        elif user and password:
            # Use username/password
            encoded_user = quote_plus(user)
            encoded_password = quote_plus(password)
            if 'mongodb+srv' in host or '.mongodb.net' in host:
                # MongoDB Atlas
                connection_string = f"mongodb+srv://{encoded_user}:{encoded_password}@{host}/{db_name}?retryWrites=true&w=majority"
                print("Connecting to MongoDB Atlas...")
                client = MongoClient(connection_string)
            else:
                # For local MongoDB, try without auth first (most common)
                print("Trying local MongoDB without authentication...")
                try:
                    client = MongoClient(host, port, serverSelectionTimeoutMS=2000)
                    client.admin.command('ping')
                    print("Connected without authentication")
                except Exception as e1:
                    # If that fails, try with auth
                    print(f"Without auth failed: {str(e1)[:50]}...")
                    connection_string = f"mongodb://{encoded_user}:{encoded_password}@{host}:{port}/{db_name}"
                    print("Trying with authentication...")
                    try:
                        client = MongoClient(connection_string, serverSelectionTimeoutMS=2000)
                        client.admin.command('ping')
                        print("Connected with authentication")
                    except Exception as e2:
                        # If both fail, raise the error
                        raise Exception(f"Both connection attempts failed. Last error: {str(e2)}")
        else:
            # No authentication
            print("Connecting to local MongoDB (no auth)...")
            client = MongoClient(host, port)
        
        # Test connection
        client.admin.command('ping')
        db = client[db_name]
        
        print("\nSuccessfully connected to MongoDB!")
        print(f"  Database: {db.name}")
        
        # List existing collections
        collections = db.list_collection_names()
        if collections:
            print(f"\n  Existing collections:")
            for collection in collections:
                count = db[collection].count_documents({})
                print(f"    - {collection}: {count} documents")
        else:
            print("\n  No existing collections found")
        
        return client, db
        
    except Exception as e:
        print(f"\nConnection failed: {str(e)}")
        print("\nTroubleshooting:")
        print("1. Make sure MongoDB is running")
        print("2. Check your .env file in backend/.env")
        print("3. Verify credentials are correct")
        print("4. For MongoDB Atlas, ensure your IP is whitelisted")
        print("5. For local MongoDB, try without authentication")
        return None, None

def seed_database(db):
    """Seed the database with sample data."""
    print("\n" + "=" * 60)
    print("Seeding Database")
    print("=" * 60)
    
    try:
        # Load seed data
        with open('seed_data.json', 'r') as f:
            seed_data = json.load(f)
        
        # Insert job descriptions
        if 'job_descriptions' in seed_data:
            jds_collection = db.job_descriptions
            existing_count = jds_collection.count_documents({})
            if existing_count > 0:
                print(f"\nFound {existing_count} existing job descriptions")
                response = input("Clear existing job descriptions? (y/n): ").strip().lower()
                if response == 'y':
                    jds_collection.delete_many({})
                    print("Cleared existing job descriptions")
            jds_collection.insert_many(seed_data['job_descriptions'])
            print(f"Inserted {len(seed_data['job_descriptions'])} job descriptions")
        
        # Insert candidates
        if 'candidates' in seed_data:
            candidates_collection = db.candidates
            existing_count = candidates_collection.count_documents({})
            if existing_count > 0:
                print(f"\nFound {existing_count} existing candidates")
                response = input("Clear existing candidates? (y/n): ").strip().lower()
                if response == 'y':
                    candidates_collection.delete_many({})
                    print("Cleared existing candidates")
            candidates_collection.insert_many(seed_data['candidates'])
            print(f"Inserted {len(seed_data['candidates'])} candidates")
        
        # Insert recruiters
        if 'recruiters' in seed_data:
            recruiters_collection = db.recruiters
            existing_count = recruiters_collection.count_documents({})
            if existing_count > 0:
                print(f"\nFound {existing_count} existing recruiters")
                response = input("Clear existing recruiters? (y/n): ").strip().lower()
                if response == 'y':
                    recruiters_collection.delete_many({})
                    print("Cleared existing recruiters")
            recruiters_collection.insert_many(seed_data['recruiters'])
            print(f"Inserted {len(seed_data['recruiters'])} recruiters")
        
        print("\n" + "=" * 60)
        print("Database seeded successfully!")
        print("=" * 60)
        
        # Show summary
        print("\nDatabase Summary:")
        print(f"  Job Descriptions: {db.job_descriptions.count_documents({})}")
        print(f"  Candidates: {db.candidates.count_documents({})}")
        print(f"  Recruiters: {db.recruiters.count_documents({})}")
        
        return True
        
    except FileNotFoundError:
        print("Error: seed_data.json not found!")
        return False
    except Exception as e:
        print(f"Error seeding database: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    # Connect to MongoDB
    client, db = connect_mongodb()
    
    if db:
        # Ask if user wants to seed
        print("\n" + "=" * 60)
        seed_choice = input("Do you want to seed the database? (y/n): ").strip().lower()
        
        if seed_choice == 'y':
            seed_database(db)
        else:
            print("Skipping seed. Database connection is working!")
        
        client.close()
        sys.exit(0)
    else:
        sys.exit(1)

