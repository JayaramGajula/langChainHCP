from .db import SessionLocal
from .models import HCP


SEED_HCPS = [
    ("Dr. Anjali Sharma", "Oncology", "Apollo Hospitals"),
    ("Dr. Ravi Patel", "Cardiology", "Fortis Healthcare"),
    ("Dr. Meera Iyer", "Endocrinology", "Manipal Hospital"),
    ("Dr. Vikram Singh", "Neurology", "AIIMS Delhi"),
    ("Dr. Priya Nair", "Pediatrics", "Rainbow Children's Hospital"),
]


def seed_hcps():
    db = SessionLocal()
    try:
        if db.query(HCP).count() == 0:
            for name, specialty, org in SEED_HCPS:
                db.add(HCP(name=name, specialty=specialty, organization=org))
            db.commit()
    finally:
        db.close()
