import sys
sys.path.insert(0, '/srv/app')

from sqlalchemy import create_engine, text
from app.core.config import settings

# Connect to database
engine = create_engine(settings.database_url)

# Create group and assign to user
with engine.begin() as conn:
    # Check if group exists
    result = conn.execute(
        text("SELECT id FROM groups WHERE name = 'TEST'")
    ).fetchone()
    
    if result:
        group_id = result[0]
        print("Group TEST already exists")
    else:
        # Create program and level first (required for group)
        # Check if program exists
        prog_result = conn.execute(
            text("SELECT id FROM programs WHERE code = 'TEST_PROG'")
        ).fetchone()
        
        if prog_result:
            prog_id = prog_result[0]
        else:
            prog_id = conn.execute(
                text("INSERT INTO programs (code, name, status) VALUES ('TEST_PROG', 'Test Program', 'active') RETURNING id")
            ).fetchone()[0]
            print(f"Created program TEST_PROG with id {prog_id}")
        
        # Check if level exists
        level_result = conn.execute(
            text("SELECT id FROM levels WHERE name = 'Test Level' AND program_id = :prog_id"),
            {"prog_id": prog_id}
        ).fetchone()
        
        if level_result:
            level_id = level_result[0]
        else:
            level_id = conn.execute(
                text("INSERT INTO levels (name, program_id, status) VALUES ('Test Level', :prog_id, 'active') RETURNING id"),
                {"prog_id": prog_id}
            ).fetchone()[0]
            print(f"Created level Test Level with id {level_id}")
        
        # Create group
        group_id = conn.execute(
            text("INSERT INTO groups (name, level_id, academic_year, status) VALUES ('TEST', :level_id, '2024-2025', 'active') RETURNING id"),
            {"level_id": level_id}
        ).fetchone()[0]
        print(f"Created group TEST with id {group_id}")
    
    # Assign group to user Test
    conn.execute(
        text("UPDATE users SET group_id = :group_id WHERE matricule = 'Test'"),
        {"group_id": group_id}
    )
    print(f"Assigned group TEST to user Test")
