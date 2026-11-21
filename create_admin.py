import sys
import os
sys.path.insert(0, '/srv/app')

from sqlalchemy import create_engine, text
from app.core.config import settings
from app.core.security import hash_password

# Connect to database
engine = create_engine(settings.database_url)

# Create test user
with engine.begin() as conn:
    # Check if test user exists
    result = conn.execute(
        text("SELECT id FROM users WHERE matricule = 'Test'")
    ).fetchone()
    
    if result:
        print("Test user already exists")
    else:
        # Insert test user
        hashed = hash_password("test123")
        conn.execute(
            text("INSERT INTO users (matricule, password_hash, first_name, last_name, user_type, status, created_at, updated_at) VALUES ('Test', :hash, 'Test', 'Student', 'student', 'active', NOW(), NOW())"),
            {"hash": hashed}
        )
        print("Test user created successfully")
        print("Matricule: Test")
        print("Password: test123")
