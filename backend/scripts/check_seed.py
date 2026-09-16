"""
Print the number of users in the database.
Used by entrypoint to decide if seeding is needed.
"""

from src.core.database import SessionLocal
from src.models.user import User

db = SessionLocal()
try:
    count = db.query(User).count()
    print(count)
finally:
    db.close()
  
