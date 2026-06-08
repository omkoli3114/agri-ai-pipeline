# main.py
from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
import uvicorn
from sqlalchemy.orm import Session
from pipeline import process_query
from database import engine, get_db
import models

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="KrishiMitra - Minimal Pipeline (demo)")

class ProfileCreate(BaseModel):
    name: str
    phone_number: str
    notification_preference: str = "sms"
    location: Optional[str] = None
    crops: Optional[str] = None
    wants_daily_prices: int = 0
    wants_govt_schemes: int = 0

class ProfileUpdate(BaseModel):
    wants_daily_prices: int
    wants_govt_schemes: int

class QueryRequest(BaseModel):
    query: str
    input_type: Optional[str] = "sms"     # 'sms' or 'voice' or 'app'
    user_category: Optional[str] = "B"    # 'A' (smartphone) or 'B' (keypad)
    location: Optional[str] = None
    lang_hint: Optional[str] = None
    farmer_id: Optional[int] = None

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/profiles")
def create_profile(profile: ProfileCreate, db: Session = Depends(get_db)):
    db_profile = models.FarmerProfile(**profile.model_dump())
    db.add(db_profile)
    try:
        db.commit()
        db.refresh(db_profile)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail="Phone number already registered or db error")
    return db_profile

@app.get("/profiles")
def get_profiles(db: Session = Depends(get_db)):
    return db.query(models.FarmerProfile).all()

@app.get("/profiles/login/{phone_number}")
def login_profile(phone_number: str, db: Session = Depends(get_db)):
    profile = db.query(models.FarmerProfile).filter(models.FarmerProfile.phone_number == phone_number).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile

@app.put("/profiles/{farmer_id}")
def update_profile(farmer_id: int, update_data: ProfileUpdate, db: Session = Depends(get_db)):
    profile = db.query(models.FarmerProfile).filter(models.FarmerProfile.id == farmer_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    profile.wants_daily_prices = update_data.wants_daily_prices
    profile.wants_govt_schemes = update_data.wants_govt_schemes
    db.commit()
    db.refresh(profile)
    return profile

@app.post("/query")
def query(req: QueryRequest, db: Session = Depends(get_db)):
    """
    Returns full pipeline trace as JSON so you can inspect each step while developing.
    """
    farmer = None
    if req.farmer_id:
        farmer = db.query(models.FarmerProfile).filter(models.FarmerProfile.id == req.farmer_id).first()
        if farmer and not req.location and farmer.location:
            req.location = farmer.location
            
    farmer_data = None
    if farmer:
        farmer_data = {
            "name": farmer.name,
            "phone_number": farmer.phone_number,
            "notification_preference": farmer.notification_preference,
            "crops": farmer.crops
        }

    result = process_query(
        query=req.query,
        input_type=req.input_type,
        user_category=req.user_category,
        location=req.location,
        lang_hint=req.lang_hint,
        farmer_data=farmer_data
    )
    return result

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
