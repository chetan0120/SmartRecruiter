# MongoDB Connection Setup

## Credentials Configured

- **Gmail**: sushh373@gmail.com
- **Password**: hqni oxce uzax tpop (Google App Password)

## Configuration Status

The credentials have been saved to `backend/.env`. 

### Current Setup: Local MongoDB

The configuration is currently set for **local MongoDB**. If you want to use **MongoDB Atlas** instead, you need to:

1. **Get your MongoDB Atlas cluster host**:
   - Log in to MongoDB Atlas
   - Go to your cluster
   - Click "Connect"
   - Copy the cluster host (e.g., `cluster0.xxxxx.mongodb.net`)

2. **Update `backend/.env`**:
   - Replace `MONGODB_HOST=localhost` with your Atlas cluster host
   - Uncomment and update `MONGODB_CONNECTION_STRING` with your cluster details

### Example MongoDB Atlas Connection String Format:

```
mongodb+srv://sushh373@gmail.com:hqnioceuzaxtpop@cluster0.xxxxx.mongodb.net/smartrecruit?retryWrites=true&w=majority
```

**Note**: Remove spaces from the password when using in connection string: `hqnioceuzaxtpop`

## Testing the Connection

To test if MongoDB is connected:

```bash
cd backend
python manage.py shell
```

Then in the shell:
```python
from api.db import get_db
db = get_db()
print("Connected to MongoDB!")
print(f"Database: {db.name}")
```

## Next Steps

1. **If using local MongoDB**: Make sure MongoDB is running locally
   ```bash
   # Using Docker
   docker run -d -p 27017:27017 --name mongodb mongo:7.0
   ```

2. **If using MongoDB Atlas**: 
   - Update the `.env` file with your cluster host
   - Make sure your IP is whitelisted in Atlas
   - Ensure the user has proper permissions

3. **Seed the database**:
   ```bash
   python seed_mongodb.py
   ```

## Email Configuration

The Gmail credentials are also configured for sending OTP emails:
- SMTP: smtp.gmail.com
- Port: 587
- User: sushh373@gmail.com
- Password: hqni oxce uzax tpop (Google App Password)

**Important**: Make sure you've enabled "Less secure app access" or created an App Password in your Google Account settings.

