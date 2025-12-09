from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List
import shutil
import os

# Import local modules
import models, schemas, auth, database
from database import engine

# Create Tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Cinema Booking Backend")

# --- Utilities ---
from fastapi.security import OAuth2PasswordBearer
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(database.get_db)):
    try:
        payload = auth.jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        username: str = payload.get("sub")
        role: str = payload.get("role")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid auth credentials")
        user = db.query(models.User).filter(models.User.username == username).first()
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except Exception:
        raise HTTPException(status_code=401, detail="Could not validate credentials")

def verify_staff(user: models.User = Depends(get_current_user)):
    if user.role != "staff":
        raise HTTPException(status_code=403, detail="Not authorized. Staff only.")
    return user

# --- 1. AUTHENTICATION ---

@app.post("/signup", response_model=schemas.Token)
def signup(user: schemas.UserCreate, db: Session = Depends(database.get_db)):
    # 1. Check if user exists
    db_user = db.query(models.User).filter(models.User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    # 2. Verify Staff Code
    if user.role == "staff":
        if user.secret_code != "1111":
            raise HTTPException(status_code=403, detail="Invalid staff security code")
    
    # 3. Create User
    hashed_pwd = auth.get_password_hash(user.password)
    new_user = models.User(username=user.username, hashed_password=hashed_pwd, role=user.role)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # 4. Generate Token
    access_token = auth.create_access_token(data={"sub": new_user.username, "role": new_user.role})
    return {"access_token": access_token, "token_type": "bearer", "role": new_user.role, "username": new_user.username}

@app.post("/login", response_model=schemas.Token)
def login(form_data: schemas.LoginData, db: Session = Depends(database.get_db)):
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    
    access_token = auth.create_access_token(data={"sub": user.username, "role": user.role})
    return {"access_token": access_token, "token_type": "bearer", "role": user.role, "username": user.username}

@app.get("/users/me")
def read_users_me(current_user: models.User = Depends(get_current_user)):
    return {"username": current_user.username, "role": current_user.role, "id": current_user.id}

# --- 2. MOVIE MANAGEMENT (STAFF ONLY) ---

# Image Upload Helper (Local Storage for MVP)
UPLOAD_DIR = "static/images"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/staff/movies")
def create_movie(
    title: str = Form(...),
    genre: str = Form(...),
    description: str = Form(...),
    duration_minutes: int = Form(...),
    rating: float = Form(...),
    poster: UploadFile = File(...),
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(verify_staff)
):
    # Save Image locally (In production, replace this block with S3 Boto3 upload)
    file_location = f"{UPLOAD_DIR}/{poster.filename}"
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(poster.file, buffer)
    
    # Create DB Entry
    new_movie = models.Movie(
        title=title, genre=genre, description=description,
        duration_minutes=duration_minutes, rating=rating, poster_url=file_location
    )
    db.add(new_movie)
    db.commit()
    db.refresh(new_movie)
    return {"status": "Movie added", "movie_id": new_movie.id}

@app.post("/staff/showtimes")
def add_showtime(showtime: schemas.ShowtimeCreate, movie_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(verify_staff)):
    new_showtime = models.Showtime(**showtime.dict(), movie_id=movie_id)
    db.add(new_showtime)
    db.commit()
    return {"status": "Showtime added"}

@app.delete("/staff/movies/{movie_id}")
def delete_movie(movie_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(verify_staff)):
    movie = db.query(models.Movie).filter(models.Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    db.delete(movie)
    db.commit()
    return {"status": "Movie deleted"}

@app.post("/staff/deals", response_model=schemas.DealResponse)
def create_deal(deal: schemas.DealCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(verify_staff)):
    new_deal = models.Deal(**deal.dict())
    db.add(new_deal)
    db.commit()
    db.refresh(new_deal)
    return new_deal

# --- 3. PUBLIC / USER APIs ---

@app.get("/movies/trending", response_model=List[schemas.MovieResponse])
def get_trending_movies(db: Session = Depends(database.get_db)):
    # Top 10 movies based on rating
    return db.query(models.Movie).order_by(models.Movie.rating.desc()).limit(10).all()

@app.get("/movies/search")
def search_movies(query: str, db: Session = Depends(database.get_db)):
    return db.query(models.Movie).filter(models.Movie.title.ilike(f"%{query}%")).all()

@app.get("/movies/{movie_id}", response_model=schemas.MovieResponse)
def get_movie_details(movie_id: int, db: Session = Depends(database.get_db)):
    movie = db.query(models.Movie).filter(models.Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie

# --- 4. BOOKING LOGIC ---

@app.get("/showtimes/{showtime_id}/seats")
def get_seats_status(showtime_id: int, db: Session = Depends(database.get_db)):
    # 

# [Image of cinema seating layout]
#  - Frontend should render this based on response
    # Returns list of ALL booked seats for this showtime
    bookings = db.query(models.Booking).filter(models.Booking.showtime_id == showtime_id).all()
    booked_seats = []
    for booking in bookings:
        booked_seats.extend(booking.seat_numbers)
    
    # Simple logic: 50 seats capacity. Frontend handles the visual grid (10 rows x 5 cols)
    return {"total_seats": 50, "booked_seats": booked_seats}

@app.post("/bookings", response_model=schemas.BookingResponse)
def book_tickets(booking: schemas.BookingCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(get_current_user)):
    # 1. Validation: Max 2 seats per user per booking?
    if len(booking.seat_numbers) > 2:
        raise HTTPException(status_code=400, detail="Maximum 2 seats allowed per booking")

    # 2. Check if seats are already taken
    existing_bookings = db.query(models.Booking).filter(models.Booking.showtime_id == booking.showtime_id).all()
    taken_seats = set()
    for b in existing_bookings:
        taken_seats.update(b.seat_numbers)
    
    for seat in booking.seat_numbers:
        if seat in taken_seats:
            raise HTTPException(status_code=400, detail=f"Seat {seat} is already booked")

    # 3. Create Booking
    new_booking = models.Booking(
        user_id=current_user.id,
        showtime_id=booking.showtime_id,
        seat_numbers=booking.seat_numbers
    )
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    
    # Fetch details for response
    showtime = db.query(models.Showtime).filter(models.Showtime.id == booking.showtime_id).first()
    
    return {
        "id": new_booking.id,
        "showtime_id": new_booking.showtime_id,
        "seat_numbers": new_booking.seat_numbers,
        "booking_time": new_booking.booking_time,
        "movie_title": showtime.movie.title,
        "branch": showtime.branch_location
    }

@app.get("/my-bookings", response_model=List[schemas.BookingResponse])
def get_my_bookings(db: Session = Depends(database.get_db), current_user: models.User = Depends(get_current_user)):
    bookings = db.query(models.Booking).filter(models.Booking.user_id == current_user.id).all()
    
    # Transform for response
    results = []
    for b in bookings:
        results.append({
            "id": b.id,
            "showtime_id": b.showtime_id,
            "seat_numbers": b.seat_numbers,
            "booking_time": b.booking_time,
            "movie_title": b.showtime.movie.title,
            "branch": b.showtime.branch_location
        })
    return results