#!/usr/bin/env python3
"""
Verify that everything is set up correctly.
"""
import sys
import os

print("=" * 60)
print("SmartRecruit Setup Verification")
print("=" * 60)

# Check MongoDB connection
print("\n1. Checking MongoDB connection...")
try:
    from pymongo import MongoClient
    client = MongoClient('localhost', 27017, serverSelectionTimeoutMS=2000)
    client.admin.command('ping')
    db = client['ai']
    print("   [OK] MongoDB connected")
    print(f"   [OK] Database 'ai' accessible")
    
    # Check collections
    collections = db.list_collection_names()
    print(f"   [OK] Found {len(collections)} collections")
    for col in collections:
        count = db[col].count_documents({})
        print(f"     - {col}: {count} documents")
except Exception as e:
    print(f"   [FAIL] MongoDB connection failed: {str(e)[:50]}")

# Check .env file
print("\n2. Checking configuration...")
env_file = os.path.join('backend', '.env')
if os.path.exists(env_file):
    print(f"   [OK] .env file exists: {env_file}")
    with open(env_file, 'r') as f:
        content = f.read()
        if 'MONGODB_DB=ai' in content:
            print("   [OK] Database set to 'ai'")
        if 'sushh373@gmail.com' in content:
            print("   [OK] Email configured")
else:
    print(f"   [FAIL] .env file not found: {env_file}")

# Check ML models
print("\n3. Checking ML models...")
model_dirs = [
    'ml/models/resume_parser',
    'ml/models/emotion_analyzer',
    'ml/models/matching_engine'
]
for model_dir in model_dirs:
    if os.path.exists(model_dir):
        print(f"   [OK] {os.path.basename(model_dir)} model exists")
    else:
        print(f"   [FAIL] {os.path.basename(model_dir)} model not found")

# Check Django
print("\n4. Checking Django setup...")
try:
    sys.path.insert(0, 'backend')
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartrecruit.settings')
    import django
    django.setup()
    from django.conf import settings
    print("   [OK] Django configured")
    print(f"   [OK] Database: {settings.MONGODB_DB}")
except Exception as e:
    print(f"   [SKIP] Django check skipped: {str(e)[:50]}")

print("\n" + "=" * 60)
print("Verification complete!")
print("=" * 60)
print("\nTo start the server:")
print("  cd backend")
print("  python manage.py runserver")
print("\nThen access:")
print("  Frontend: http://localhost:3000")
print("  Backend API: http://localhost:8000")
print("  API Docs: http://localhost:8000/swagger/")

