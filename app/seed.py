from app.database import SessionLocal, engine
from app.models import Base, Customer, Recipient

Base.metadata.create_all(engine)

with SessionLocal() as db:
    if db.query(Customer).count() == 0:
        db.add_all([
            Customer(id=1, full_name="Rose Mugwira", email="rose@example.com"),
            Customer(id=2, full_name="Pretty Chuma", email="pretty@example.com"),
            Recipient(id=1, customer_id=1, full_name="Blessing Moyo"),
            Recipient(id=2, customer_id=2, full_name="Tapiwa Sibanda"),
        ])
        db.commit()
        print("Sample data added")