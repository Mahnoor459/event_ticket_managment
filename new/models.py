from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, ARRAY, Text, Boolean
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String)  # "staff" or "user"
    
    bookings = relationship("Booking", back_populates="user")

class Movie(Base):
    __tablename__ = "movies"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    genre = Column(String)
    poster_url = Column(String) # S3 URL
    description = Column(Text)
    duration_minutes = Column(Integer)
    rating = Column(Float) # Staff provided rating
    
    showtimes = relationship("Showtime", back_populates="movie", cascade="all, delete-orphan")

class Showtime(Base):
    __tablename__ = "showtimes"
    id = Column(Integer, primary_key=True, index=True)
    movie_id = Column(Integer, ForeignKey("movies.id"))
    branch_location = Column(String)
    start_time = Column(DateTime) # Stores Date and Time
    total_seats = Column(Integer, default=50)
    
    movie = relationship("Movie", back_populates="showtimes")
    bookings = relationship("Booking", back_populates="showtime")

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    showtime_id = Column(Integer, ForeignKey("showtimes.id"))
    seat_numbers = Column(ARRAY(String)) # Stores ["A1", "A2"]
    booking_time = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="bookings")
    showtime = relationship("Showtime", back_populates="bookings")

class Deal(Base):
    __tablename__ = "deals"
    id = Column(Integer, primary_key=True, index=True)
    discount_percentage = Column(Float)
    description = Column(String)