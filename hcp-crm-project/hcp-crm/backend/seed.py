"""Run: python seed.py -- creates a couple of sample HCPs to log interactions against."""
from app.database import SessionLocal, Base, engine
from app.models import HCP

Base.metadata.create_all(bind=engine)
db = SessionLocal()

sample_hcps = [
    HCP(name="Dr. Anjali Sharma", specialty="Cardiology", hospital="Fortis Hospital, Delhi",
        email="anjali.sharma@example.com", phone="9876500001"),
    HCP(name="Dr. Rohit Verma", specialty="Endocrinology", hospital="Apollo Hospital, Mumbai",
        email="rohit.verma@example.com", phone="9876500002"),
    HCP(name="Dr. Priya Nair", specialty="Oncology", hospital="AIIMS, New Delhi",
        email="priya.nair@example.com", phone="9876500003"),
]

for hcp in sample_hcps:
    exists = db.query(HCP).filter(HCP.name == hcp.name).first()
    if not exists:
        db.add(hcp)

db.commit()
print("Seeded HCPs:", [h.name for h in db.query(HCP).all()])
db.close()
