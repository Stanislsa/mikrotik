import sys
sys.path.insert(0, '/srv/app')

from sqlalchemy import create_engine, text
from app.core.config import settings
from datetime import datetime, time

# Connect to database
engine = create_engine(settings.database_url)

# Create timetable entry for group TEST
with engine.begin() as conn:
    # Get group id
    group_result = conn.execute(
        text("SELECT id FROM groups WHERE name = 'TEST'")
    ).fetchone()
    
    if not group_result:
        print("Group TEST not found")
        exit(1)
    
    group_id = group_result[0]
    
    # Create a course first (required for timetable)
    course_result = conn.execute(
        text("SELECT id FROM courses WHERE code = 'TEST_COURSE'")
    ).fetchone()
    
    if course_result:
        course_id = course_result[0]
    else:
        course_id = conn.execute(
            text("INSERT INTO courses (code, name, status) VALUES ('TEST_COURSE', 'Test Course', 'active') RETURNING id")
        ).fetchone()[0]
        print(f"Created course TEST_COURSE with id {course_id}")
    
    # Create timetable entry for today (all day access)
    today = datetime.now().strftime("%Y-%m-%d")
    entry_id = conn.execute(
        text("""
            INSERT INTO timetable_entries 
            (group_id, course_id, weekday, specific_date, start_time, end_time, timezone_name, status, created_at, updated_at)
            VALUES 
            (:group_id, :course_id, NULL, :date, '00:00', '23:59', 'Indian/Antananarivo', 'active', NOW(), NOW())
            RETURNING id
        """),
        {"group_id": group_id, "course_id": course_id, "date": today}
    ).fetchone()[0]
    
    print(f"Created timetable entry {entry_id} for group TEST on {today} (all day)")
