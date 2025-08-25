from app.models.user import User
from app.models.order import Order
from app.models.phone import Phone  # Waa muhiim in la import gareeyo
from app.database import SessionLocal

# Isticmaal session-ka saxda ah
session = SessionLocal()

# Hel dhammaan users active ah ee weli haysta inactive_reason
users = session.query(User).filter(User.status == "active", User.inactive_reason.isnot(None)).all()

for user in users:
    print(f"Fixing user: {user.full_name} (id={user.id})")
    user.inactive_reason = None

session.commit()
print("All active users' inactive_reason have been cleared.")
session.close() 