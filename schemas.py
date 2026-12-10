
from pydantic import BaseModel, Field
from typing import Optional, List


class DestinationCreate(BaseModel):

    name: str
    city: str
    state: str
    country: str = "India"
    description: Optional[str] = None
    famous_for: Optional[str] = None
    entry_fee: float = 0
    district: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    category_tags: List[str] = Field(default_factory=list)
    source: str = "manual"
    opening_hours: Optional[str] = None
    closed_days: Optional[str] = None
    fee_details: dict = Field(default_factory=dict)
    booking_url: Optional[str] = None
    information_url: Optional[str] = None
    best_months: Optional[str] = None
    ideal_time: Optional[str] = None
    average_duration_minutes: Optional[int] = None
    crowd_level: Optional[str] = None
    railway_station: Optional[str] = None
    airport: Optional[str] = None
    transport_options: List[str] = Field(default_factory=list)
    wheelchair_accessible: Optional[str] = None
    parking_available: Optional[str] = None
    vibe_tags: List[str] = Field(default_factory=list)
    nearby_itinerary: List[dict] = Field(default_factory=list)
    local_tips: List[str] = Field(default_factory=list)
    rating: float = 0
    review_count: int = 0


class DestinationResponse(BaseModel):

    id: int
    name: str
    city: str
    state: str
    country: str
    description: Optional[str] = None
    famous_for: Optional[str] = None
    entry_fee: float
    district: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    category_tags: List[str] = Field(default_factory=list)
    source: Optional[str] = None
    opening_hours: Optional[str] = None
    closed_days: Optional[str] = None
    fee_details: Optional[dict] = None
    booking_url: Optional[str] = None
    information_url: Optional[str] = None
    best_months: Optional[str] = None
    ideal_time: Optional[str] = None
    average_duration_minutes: Optional[int] = None
    crowd_level: Optional[str] = None
    railway_station: Optional[str] = None
    airport: Optional[str] = None
    transport_options: List[str] = Field(default_factory=list)
    wheelchair_accessible: Optional[str] = None
    parking_available: Optional[str] = None
    vibe_tags: List[str] = Field(default_factory=list)
    nearby_itinerary: List[dict] = Field(default_factory=list)
    local_tips: List[str] = Field(default_factory=list)
    rating: float = 0
    review_count: int = 0

    class Config:
        from_attributes = True
