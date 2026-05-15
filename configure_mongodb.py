#!/usr/bin/env python3
"""
Script to configure MongoDB connection with Google authentication.
This will update the backend/.env file with MongoDB connection details.
"""
import os
import sys

def configure_mongodb():
    """Configure MongoDB connection."""
    print("=" * 60)
    print("MongoDB Connection Configuration")
    print("=" * 60)
    print("\nPlease provide the following information:")
    print("(This is for MongoDB Atlas connection with Google authentication)\n")
    
    # Get Gmail address
    gmail = input("Enter your Gmail address: ").strip()
    if not gmail or '@' not in gmail:
        print("Error: Invalid email address")
        return False
    
    # Get 16-digit PIN
    pin = input("Enter your Google 16-digit PIN: ").strip()
    if not pin or len(pin) != 16 or not pin.isdigit():
        print("Error: PIN must be exactly 16 digits")
        return False
    
    # MongoDB Atlas connection string format
    # Format: mongodb+srv://<username>:<password>@cluster.mongodb.net/<dbname>?retryWrites=true&w=majority
    # For Google authentication, the username is the email and password is the PIN
    
    # Get cluster details
    print("\nMongoDB Atlas Cluster Details:")
    cluster_host = input("Enter cluster host (e.g., cluster0.xxxxx.mongodb.net): ").strip()
    if not cluster_host:
        print("Error: Cluster host is required")
        return False
    
    db_name = input("Enter database name (default: smartrecruit): ").strip() or "smartrecruit"
    
    # Construct connection string
    # Note: For Google authentication, you may need to URL encode the email and PIN
    from urllib.parse import quote_plus
    encoded_email = quote_plus(gmail)
    encoded_pin = quote_plus(pin)
    
    connection_string = f"mongodb+srv://{encoded_email}:{encoded_pin}@{cluster_host}/{db_name}?retryWrites=true&w=majority"
    
    # Update .env file
    env_file = os.path.join('backend', '.env')
    
    # Read existing .env if it exists
    env_vars = {}
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    
    # Update MongoDB settings
    env_vars['MONGODB_HOST'] = cluster_host
    env_vars['MONGODB_PORT'] = '27017'  # Default for Atlas
    env_vars['MONGODB_DB'] = db_name
    env_vars['MONGODB_USER'] = gmail
    env_vars['MONGODB_PASSWORD'] = pin
    env_vars['MONGODB_CONNECTION_STRING'] = connection_string
    
    # Write updated .env file
    with open(env_file, 'w') as f:
        f.write("# Django Settings\n")
        f.write(f"SECRET_KEY={env_vars.get('SECRET_KEY', 'your-secret-key-here')}\n")
        f.write(f"DEBUG={env_vars.get('DEBUG', 'True')}\n")
        f.write(f"JWT_SECRET_KEY={env_vars.get('JWT_SECRET_KEY', 'your-jwt-secret-key-here')}\n")
        f.write("\n# MongoDB Settings\n")
        f.write(f"MONGODB_HOST={env_vars['MONGODB_HOST']}\n")
        f.write(f"MONGODB_PORT={env_vars['MONGODB_PORT']}\n")
        f.write(f"MONGODB_DB={env_vars['MONGODB_DB']}\n")
        f.write(f"MONGODB_USER={env_vars['MONGODB_USER']}\n")
        f.write(f"MONGODB_PASSWORD={env_vars['MONGODB_PASSWORD']}\n")
        f.write(f"MONGODB_CONNECTION_STRING={env_vars['MONGODB_CONNECTION_STRING']}\n")
        f.write("\n# Email Settings (for OTP)\n")
        f.write(f"EMAIL_HOST={env_vars.get('EMAIL_HOST', 'smtp.gmail.com')}\n")
        f.write(f"EMAIL_PORT={env_vars.get('EMAIL_PORT', '587')}\n")
        f.write(f"EMAIL_HOST_USER={env_vars.get('EMAIL_HOST_USER', gmail)}\n")
        f.write(f"EMAIL_HOST_PASSWORD={env_vars.get('EMAIL_HOST_PASSWORD', '')}\n")
    
    print(f"\n✓ Configuration saved to {env_file}")
    print("\nMongoDB connection configured successfully!")
    print(f"  Database: {db_name}")
    print(f"  Host: {cluster_host}")
    print(f"  User: {gmail}")
    
    return True

if __name__ == '__main__':
    success = configure_mongodb()
    sys.exit(0 if success else 1)

