import pandas as pd
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from app.models.phone import Phone
import os
from dotenv import load_dotenv

# ✅ Load environment variables
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

# ✅ Load hybrid dataset (CSV)
CSV_PATH = r"C:\Users\SCRPC\Desktop\RS\Cleaned_Hybrid_Dataset.csv"
df = pd.read_csv(CSV_PATH)

# ✅ Database session using env DATABASE_URL
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

inserted = 0

try:
    for _, row in df.iterrows():
        model_name = str(row["Model"]).strip()
        brand = str(row["Brand"]).strip()
        phone_id = f"{brand}_{model_name}".replace(" ", "_")

        # ✅ Hubi haddii uu horey ugu jiro
        existing = db.query(Phone).filter(Phone.model_name == model_name).first()
        if not existing:
            new_phone = Phone(id=phone_id, model_name=model_name, brand=brand)
            db.add(new_phone)
            db.commit()
            inserted += 1

    print(f"✅ {inserted} new phones inserted successfully from hybrid dataset.")

except Exception as e:
    print("❌ Error seeding phones:", e)

finally:
    db.close() 