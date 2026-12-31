import sys
sys.path.insert(0, r"C:\Users\karri.chandu\Desktop\HR_DESK\backend")

# Test importing db module
try:
    from app.db.database import engine, Base
    print("db.database OK")
except ImportError as e:
    print(f"db.database failed: {e}")

# Test importing Models
try:
    from app.db.Models import User, Ticket
    print("db.Models OK")
except ImportError as e:
    print(f"db.Models failed: {e}")