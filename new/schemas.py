from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

# --- Auth Schemas ---
class UserCreate(BaseModel):
    username: str
    password: str
    role: str # 'staff' or 'user'
    secret_code: Optional[str] = None # Only for staff

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    username: str

class LoginData(BaseModel):
    username: str
    password: str

# --- Movie Schemas ---
class ShowtimeBase(BaseModel):
    branch_location: str
    start_time: datetime
    total_seats: int = 50

class ShowtimeCreate(ShowtimeBase):
    pass

class ShowtimeResponse(ShowtimeBase):
    id: int
    movie_id: int
    class Config:
        orm_mode = True

class MovieCreate(BaseModel):
    title: str
    genre: str
    description: str
    duration_minutes: int
    rating: float

class MovieResponse(MovieCreate):
    id: int
    poster_url: Optional[str] = None
    showtimes: List[ShowtimeResponse] = []
    class Config:
        orm_mode = True

# --- Booking Schemas ---
class BookingCreate(BaseModel):
    showtime_id: int
    seat_numbers: List[str]

class BookingResponse(BaseModel):
    id: int
    showtime_id: int
    seat_numbers: List[str]
    booking_time: datetime
    movie_title: str # Calculated field
    branch: str      # Calculated field
    class Config:
        orm_mode = True

# --- Deal Schemas ---
class DealCreate(BaseModel):
    discount_percentage: float
    description: str

class DealResponse(DealCreate):
    id: int
    class Config:
        orm_mode = True