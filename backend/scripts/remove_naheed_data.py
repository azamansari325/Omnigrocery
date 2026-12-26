"""
backend/scripts/remove_naheed_data.py

Purges all Naheed.pk records from the database's scraped_prices table.
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.models import ScrapedPrice

def remove_naheed():
    db = SessionLocal()
    try:
        deleted = db.query(ScrapedPrice).filter(
            ScrapedPrice.store_name.ilike("%naheed%")
        ).delete(synchronize_session=False)
        db.commit()
        print(f"Successfully deleted {deleted} Naheed records from database.")
    except Exception as e:
        db.rollback()
        print(f"Error removing Naheed data: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    remove_naheed()
