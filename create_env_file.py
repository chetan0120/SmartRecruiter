#!/usr/bin/env python3
"""
Create .env file with MongoDB and email credentials.
"""
import os
import secrets

# User credentials
GMAIL = "sushh373@gmail.com"
PASSWORD = "hqni oxce uzax tpop"
PASSWORD_CLEAN = PASSWORD.replace(" ", "")  # Remove spaces

# Generate secure keys
SECRET_KEY = secrets.token_urlsafe(50)
JWT_SECRET_KEY = secrets.token_urlsafe(50)

# Create .env content
env_content = f"""# Django Settings
SECRET_KEY={SECRET_KEY}
DEBUG=True
JWT_SECRET_KEY={JWT_SECRET_KEY}

# MongoDB Settings
# For local MongoDB (default)
MONGODB_HOST=localhost
MONGODB_PORT=27017
MONGODB_DB=ai
MONGODB_USER={GMAIL}
MONGODB_PASSWORD={PASSWORD_CLEAN}

# For MongoDB Atlas, uncomment and update:
# MONGODB_HOST=cluster0.xxxxx.mongodb.net
# MONGODB_CONNECTION_STRING=mongodb+srv://{GMAIL}:{PASSWORD_CLEAN}@cluster0.xxxxx.mongodb.net/ai?retryWrites=true&w=majority

# Email Settings (for OTP)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER={GMAIL}
EMAIL_HOST_PASSWORD={PASSWORD_CLEAN}
"""

# Write to backend/.env
env_file = os.path.join('backend', '.env')
with open(env_file, 'w') as f:
    f.write(env_content)

print(f"Created {env_file}")
print(f"\nMongoDB Configuration:")
print(f"  User: {GMAIL}")
print(f"  Database: ai")
print(f"  Host: localhost (update for Atlas)")
print(f"\nEmail Configuration:")
print(f"  SMTP: smtp.gmail.com")
print(f"  User: {GMAIL}")
print(f"\nNote: For MongoDB Atlas, update MONGODB_HOST in .env with your cluster host")

