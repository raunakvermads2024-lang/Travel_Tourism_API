
from sqlalchemy import Column, Integer, String, Text, Float, Index, DateTime, ForeignKey, func
from database import Base

class Destination(Base):

    __tablename__ = "destinations"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=False)

    city = Column(String(100), nullable=False)

    state = Column(String(100), nullable=False)

    country = Column(String(100), default="India")

    description = Column(Text)

    famous_for = Column(String(100))

    entry_fee = Column(Float, default=0) 

    # Geo-semantic discovery fields. JSON is stored as text to keep SQLite
    # deployable without PostGIS; migrations add these to existing databases.
    district = Column(String(120), index=True)
    latitude = Column(Float)
    longitude = Column(Float)
    category_tags = Column(Text, default="[]")
    source = Column(String(40), default="manual", index=True)
    source_id = Column(String(160))
    opening_hours = Column(Text)
    closed_days = Column(Text)
    fee_details = Column(Text)
    booking_url = Column(Text)
    information_url = Column(Text)
    best_months = Column(Text)
    ideal_time = Column(Text)
    average_duration_minutes = Column(Integer)
    crowd_level = Column(String(40))
    railway_station = Column(Text)
    airport = Column(Text)
    transport_options = Column(Text)
    wheelchair_accessible = Column(String(40))
    parking_available = Column(String(40))
    vibe_tags = Column(Text, default="[]")
    nearby_itinerary = Column(Text, default="[]")
    local_tips = Column(Text, default="[]")
    rating = Column(Float, default=0)
    review_count = Column(Integer, default=0)
    embedding = Column(Text)
    embedding_model = Column(String(100))
    last_enriched_at = Column(String(40))


Index("ix_destinations_lat_lon", Destination.latitude, Destination.longitude)


class User(Base):
    """A locally stored email/password or Google account."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    google_sub = Column(String(255), nullable=False, unique=True, index=True)
    email = Column(String(320), nullable=False, unique=True, index=True)
    name = Column(String(200), nullable=False)
    picture_url = Column(Text)
    password_hash = Column(String(255))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_login_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class LoginEvent(Base):
    """A timestamped record for every successful sign-in."""

    __tablename__ = "login_events"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    method = Column(String(20), nullable=False)
    logged_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)


from sqlalchemy import Column, Integer, String, Float, Text
from database import Base

class TouristPlace(Base):
    __tablename__ = "tourist_places"

    id = Column(Integer, primary_key=True, index=True)
    city = Column(String(100), index=True)
    category = Column(String(100))
    name = Column(String(200))
    address = Column(String(300))
    latitude = Column(Float)
    longitude = Column(Float)
    categories = Column(Text)
