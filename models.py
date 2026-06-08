from sqlalchemy import Column, Integer, String
from database import Base

class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    phone_number = Column(String, unique=True, index=True)
    notification_preference = Column(String, default="sms") # 'sms' or 'whatsapp'
    location = Column(String)
    crops = Column(String) # e.g., "wheat, rice"
    wants_daily_prices = Column(Integer, default=0) # Using Integer 0/1 for SQLite boolean
    wants_govt_schemes = Column(Integer, default=0)
