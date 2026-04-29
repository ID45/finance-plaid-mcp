# src/config.py
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Plaid Configuration
PLAID_CLIENT_ID = os.getenv('PLAID_CLIENT_ID')
PLAID_SECRET = os.getenv('PLAID_SECRET')
PLAID_ENV = os.getenv('PLAID_ENV', 'sandbox')

# Validate configuration
if not PLAID_CLIENT_ID or not PLAID_SECRET:
    raise ValueError("Missing Plaid credentials. Check your .env file!")

# Data directory
DATA_DIR = os.getenv('DATA_DIR', r'C:\Users\iudoe\OneDrive\Desktop\finance-plaid-mcp\data')
try:
       os.makedirs(DATA_DIR, exist_ok=True)
except (PermissionError, OSError):
       pass  # Directory might already exist or we don't have permissions

print(f"[OK] Configuration loaded")
print(f"   Plaid Environment: {PLAID_ENV}")
print(f"   Data Directory: {DATA_DIR}")