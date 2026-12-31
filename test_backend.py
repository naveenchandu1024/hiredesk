import sys
sys.path.insert(0, r"C:\Users\karri.chandu\Desktop\HR_DESK\backend")

from db.database import engine, Base
from db.Models import User, Ticket, CaseEvent, Approval
print("Backend imports OK")
print(f"Database tables: {list(Base.metadata.tables.keys())}")