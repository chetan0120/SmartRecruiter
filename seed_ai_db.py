#!/usr/bin/env python3
"""
Connect to MongoDB and seed the 'ai' database.
Non-interactive version for terminal use.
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

def connect_mongodb(db_name='ai'):
    """Connect to MongoDB."""
    env_vars = load_env()
    
    # Get connection details
    host = env_vars.get('MONGODB_HOST', 'localhost')
    port = int(env_vars.get('MONGODB_PORT', 27017))
    user = env_vars.get('MONGODB_USER', '')
    password = env_vars.get('MONGODB_PASSWORD', '')
    connection_string = env_vars.get('MONGODB_CONNECTION_STRING', '')
    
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
            # Replace database name in connection string if needed
            if '/smartrecruit' in connection_string:
                connection_string = connection_string.replace('/smartrecruit', f'/{db_name}')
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
                    client = MongoClient(host, port, serverSelectionTimeoutMS=3000)
                    client.admin.command('ping')
                    print("Connected without authentication")
                except Exception as e1:
                    # If that fails, try with auth
                    print(f"Without auth failed, trying with authentication...")
                    connection_string = f"mongodb://{encoded_user}:{encoded_password}@{host}:{port}/{db_name}"
                    client = MongoClient(connection_string, serverSelectionTimeoutMS=3000)
                    client.admin.command('ping')
                    print("Connected with authentication")
        else:
            # No authentication
            print("Connecting to local MongoDB (no auth)...")
            client = MongoClient(host, port, serverSelectionTimeoutMS=3000)
        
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
        print("1. Make sure MongoDB is running: mongod or docker run -d -p 27017:27017 mongo:7.0")
        print("2. Check your .env file in backend/.env")
        print("3. For local MongoDB, it usually doesn't need authentication")
        return None, None

def seed_database(db, clear_existing=False):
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
                if clear_existing:
                    jds_collection.delete_many({})
                    print(f"Cleared {existing_count} existing job descriptions")
                else:
                    print(f"Found {existing_count} existing job descriptions (keeping them)")
            jds_collection.insert_many(seed_data['job_descriptions'])
            print(f"Inserted {len(seed_data['job_descriptions'])} job descriptions")
        
        # Insert candidates
        if 'candidates' in seed_data:
            candidates_collection = db.candidates
            existing_count = candidates_collection.count_documents({})
            if existing_count > 0:
                if clear_existing:
                    candidates_collection.delete_many({})
                    print(f"Cleared {existing_count} existing candidates")
                else:
                    print(f"Found {existing_count} existing candidates (keeping them)")
            candidates_collection.insert_many(seed_data['candidates'])
            print(f"Inserted {len(seed_data['candidates'])} candidates")
        
        # Insert recruiters
        if 'recruiters' in seed_data:
            recruiters_collection = db.recruiters
            existing_count = recruiters_collection.count_documents({})
            if existing_count > 0:
                if clear_existing:
                    recruiters_collection.delete_many({})
                    print(f"Cleared {existing_count} existing recruiters")
                else:
                    print(f"Found {existing_count} existing recruiters (keeping them)")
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
    # Use 'ai' database as mentioned by user
    db_name = 'ai'
    
    # Check command line arguments
    if len(sys.argv) > 1:
        db_name = sys.argv[1]
    
    clear_existing = '--clear' in sys.argv or '-c' in sys.argv
    
    # Connect to MongoDB
    client, db = connect_mongodb(db_name)
    
    if db is not None:
        # Seed the database
        print(f"\nSeeding database '{db_name}'...")
        if clear_existing:
            print("(Clearing existing data)")
        seed_database(db, clear_existing=clear_existing)
        
        client.close()
        print("\nDone!")
        sys.exit(0)
    else:
        print("\nFailed to connect. Please check your MongoDB setup.")
        sys.exit(1)

