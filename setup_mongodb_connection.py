#!/usr/bin/env python3
"""
Quick setup script for MongoDB connection.
"""
import os
from urllib.parse import quote_plus

# User provided credentials
GMAIL = "sushh373@gmail.com"
PASSWORD = "hqni oxce uzax tpop"  # Google App Password (remove spaces)
PASSWORD_CLEAN = PASSWORD.replace(" ", "")  # Remove spaces for connection string

# MongoDB Atlas connection (you'll need to provide cluster host)
# For now, we'll set up for local MongoDB or you can provide Atlas cluster
CLUSTER_HOST = input("Enter MongoDB Atlas cluster host (or press Enter for localhost): ").strip()

if CLUSTER_HOST:
    # MongoDB Atlas connection
    encoded_email = quote_plus(GMAIL)
    encoded_password = quote_plus(PASSWORD_CLEAN)
    connection_string = f"mongodb+srv://{encoded_email}:{encoded_password}@{CLUSTER_HOST}/smartrecruit?retryWrites=true&w=majority"
    mongodb_host = CLUSTER_HOST
    mongodb_port = "27017"
else:
    # Local MongoDB
    connection_string = f"mongodb://localhost:27017/smartrecruit"
    mongodb_host = "localhost"
    mongodb_port = "27017"

# Update .env file
env_file = os.path.join('backend', '.env')

# Generate secret keys if needed
import secrets
secret_key = secrets.token_urlsafe(50)
jwt_secret = secrets.token_urlsafe(50)

# Write .env file
with open(env_file, 'w') as f:
    f.write("# Django Settings\n")
    f.write(f"SECRET_KEY={secret_key}\n")
    f.write(f"DEBUG=True\n")
    f.write(f"JWT_SECRET_KEY={jwt_secret}\n")
    f.write("\n# MongoDB Settings\n")
    f.write(f"MONGODB_HOST={mongodb_host}\n")
    f.write(f"MONGODB_PORT={mongodb_port}\n")
    f.write(f"MONGODB_DB=smartrecruit\n")
    f.write(f"MONGODB_USER={GMAIL}\n")
    f.write(f"MONGODB_PASSWORD={PASSWORD_CLEAN}\n")
    if CLUSTER_HOST:
        f.write(f"MONGODB_CONNECTION_STRING={connection_string}\n")
    f.write("\n# Email Settings (for OTP)\n")
    f.write(f"EMAIL_HOST=smtp.gmail.com\n")
    f.write(f"EMAIL_PORT=587\n")
    f.write(f"EMAIL_HOST_USER={GMAIL}\n")
    f.write(f"EMAIL_HOST_PASSWORD={PASSWORD_CLEAN}\n")

print(f"\n✓ Configuration saved to {env_file}")
print(f"\nMongoDB Configuration:")
print(f"  Host: {mongodb_host}")
print(f"  Port: {mongodb_port}")
print(f"  Database: smartrecruit")
print(f"  User: {GMAIL}")
if CLUSTER_HOST:
    print(f"  Connection: MongoDB Atlas")
    print(f"  Cluster: {CLUSTER_HOST}")
else:
    print(f"  Connection: Local MongoDB")
print(f"\nEmail Configuration:")
print(f"  SMTP: smtp.gmail.com")
print(f"  User: {GMAIL}")
print(f"  Using Google App Password for authentication")

