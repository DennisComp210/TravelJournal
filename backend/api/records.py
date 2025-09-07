from __future__ import annotations
from datetime import date as DateOnly
from typing import Annotated
import httpx
from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import and_, or_, select, func
from sqlalchemy.orm import Session, selectinload
from database import get_session
from api.auth import get_current_user
from models.records import Record
from models.locations import Location
from models.users import User

router = APIRouter(prefix="/records", tags=["Records"])

# External Open-Meteo APIs
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


# Schemas
Rating = Annotated[int, Field(ge=1, le=5)]


class RecordRequest(BaseModel):
    title: str = Field(..., description="Travel journal title")
    visited_at: DateOnly = Field(..., description="Date of visit (YYYY-MM-DD)")
    rating: Rating = Field(..., description="Rating on a 5 stars scale")
    notes: str = Field(..., min_length=1, description="Travel journal notes")
    city: str = Field(..., description="City name")
    country: str = Field(..., description="Country name")


class RecordUpdate(BaseModel):
    title: str | None = Field(None, description="New title")
    notes: str | None = Field(None, description="New notes")
    rating: Rating | None = Field(None, description="New rating on a 5 stars scale")


class RecordResponse(BaseModel):
    id: int
    user_id: int
    title: str
    visited_at: DateOnly
    rating: int
    notes: str
    elevation: float | None = None
    temp: float | None = None
    wind_speed: float | None = None
    city: str
    country: str

    model_config = ConfigDict(from_attributes=True)


class LocationResponse(BaseModel):
    id: int
    city: str
    country: str

    model_config = ConfigDict(from_attributes=True)


# Helper functions
def _normalize_whitespace(text: str) -> str:
    return " ".join(text.strip().split())


def _find_location(session: Session, city: str, country: str) -> Location | None:
    return session.execute(
        select(Location).where(
            func.lower(Location.city) == city.lower(),
            func.lower(Location.country) == country.lower(),
        )
    ).scalar_one_or_none()


def _fetch_geocode_coordinates(city: str, country: str) -> tuple[float, float] | None:
    with httpx.Client(timeout=6) as client:
        response = client.get(
            GEOCODE_URL,
            params={"name": city, "count": 5, "format": "json"},
        )
        if response.status_code != 200:
            return None

        data = response.json()
        results = data.get("results") or []

        for result in results:
            if str(result.get("country", "")).lower() == country.lower():
                return float(result["latitude"]), float(result["longitude"])

        if results:
            first = results[0]
            return float(first["latitude"]), float(first["longitude"])

    return None


def _fetch_weather_snapshot(
    latitude: float,
    longitude: float,
    visited_date: DateOnly,
) -> tuple[float | None, float | None, float | None]:
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": visited_date.isoformat(),
        "end_date": visited_date.isoformat(),
        "daily": "temperature_2m_mean,wind_speed_10m_max",
        "timezone": "UTC",
    }
    with httpx.Client(timeout=6) as client:
        response = client.get(ARCHIVE_URL, params=params)
        if response.status_code != 200:
            return None, None, None

        payload = response.json()
        elevation = (
            float(payload.get("elevation"))
            if payload.get("elevation") is not None
            else None
        )

        daily = payload.get("daily") or {}
        daily_temps = daily.get("temperature_2m_mean") or []
        daily_wind_ms = daily.get("wind_speed_10m_max") or []

        temp_c_mean = float(daily_temps[0]) if daily_temps else None
        wind_ms_max = float(daily_wind_ms[0]) if daily_wind_ms else None
        wind_kph_max = wind_ms_max * 3.6 if wind_ms_max is not None else None

        return elevation, temp_c_mean, wind_kph_max


def _get_or_create_location(session: Session, city: str, country: str) -> Location:
    normalized_city = _normalize_whitespace(city)
    normalized_country = _normalize_whitespace(country)

    existing = _find_location(session, normalized_city, normalized_country)
    if existing:
        return existing

    coordinates = _fetch_geocode_coordinates(normalized_city, normalized_country)
    if not coordinates:
        raise HTTPException(
            status_code=400, detail="Could not resolve city/country to coordinates"
        )

    latitude, longitude = coordinates
    location = Location(
        city=normalized_city, country=normalized_country, lat=latitude, lon=longitude
    )
    session.add(location)
    session.commit()
    session.refresh(location)
    return location


def _to_record_response(record: Record) -> RecordResponse:
    location = record.location
    return RecordResponse(
        id=record.id,
        user_id=record.user_id,
        title=record.title,
        visited_at=record.visited_at,
        rating=record.rating,
        notes=record.notes,
        elevation=record.elevation,
        temp=record.temp,
        wind_speed=record.wind_speed,
        city=location.city,
        country=location.country,
    )


# Record endpoints
@router.post(
    "",
    response_model=RecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new record",
    description="Create a new travel journal record. External APIs are used to get information on latitude, longitude, and historical weather information",
)
def create_record(
    new_record: RecordRequest,
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    location = _get_or_create_location(session, new_record.city, new_record.country)

    elevation, temp_c_mean, wind_kph_max = _fetch_weather_snapshot(
        latitude=location.lat,
        longitude=location.lon,
        visited_date=new_record.visited_at,
    )

    record = Record(
        user_id=current_user.id,
        location_id=location.id,
        title=_normalize_whitespace(new_record.title),
        visited_at=new_record.visited_at,
        rating=int(new_record.rating),
        notes=_normalize_whitespace(new_record.notes),
        elevation=elevation,
        temp=temp_c_mean,
        wind_speed=wind_kph_max,
    )

    record.location = location
    session.add(record)
    session.commit()
    session.refresh(record)
    return _to_record_response(record)


@router.get(
    "",
    response_model=list[RecordResponse],
    summary="Get all records",
    description="Get all records with optional filters. Sorted by descending visited_at",
)
def get_records(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    city: str | None = Query(None, description="Filter by city"),
    country: str | None = Query(None, description="Filter by country"),
    visited_from: DateOnly | None = Query(
        None, description="Visited on/after (YYYY-MM-DD)"
    ),
    visited_to: DateOnly | None = Query(
        None, description="Visited on/before (YYYY-MM-DD)"
    ),
    min_rating: int | None = Query(
        None, ge=1, le=5, description="Filter by minimum rating"
    ),
    max_rating: int | None = Query(
        None, ge=1, le=5, description="Filter by maximum rating"
    ),
    query: str | None = Query(
        None, description="Search in title or notes (case-insensitive)"
    ),
):
    statement = select(Record).options(selectinload(Record.location))

    if city or country:
        statement = statement.join(Location, Record.location_id == Location.id)

    conditions = []
    if city:
        conditions.append(func.lower(Location.city) == city.strip().lower())

    if country:
        conditions.append(func.lower(Location.country) == country.strip().lower())

    if visited_from:
        conditions.append(Record.visited_at >= visited_from)

    if visited_to:
        conditions.append(Record.visited_at <= visited_to)

    if min_rating is not None:
        conditions.append(Record.rating >= min_rating)

    if max_rating is not None:
        conditions.append(Record.rating <= max_rating)

    if query:
        like = f"%{query.strip().lower()}%"
        conditions.append(
            or_(
                func.lower(Record.title).like(like),
                func.lower(Record.notes).like(like),
            )
        )

    if conditions:
        statement = statement.where(and_(*conditions))

    statement = statement.order_by(Record.visited_at.desc(), Record.id.desc())
    records = session.execute(statement).scalars().all()
    return [_to_record_response(record) for record in records]


@router.get(
    "/mine",
    response_model=list[RecordResponse],
    summary="Get all record for the current user",
    description="Get all records created by the current user with optional filters. Sorted by descending visited_at",
)
def get_my_records(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    visited_from: DateOnly | None = Query(
        None, description="Visited on/after (YYYY-MM-DD)"
    ),
    visited_to: DateOnly | None = Query(
        None, description="Visited on/before (YYYY-MM-DD)"
    ),
    min_rating: int | None = Query(
        None, ge=1, le=5, description="Filter by minimum rating"
    ),
    max_rating: int | None = Query(
        None, ge=1, le=5, description="Filter by maximum rating"
    ),
    query: str | None = Query(
        None, description="Search in title or notes (case-insensitive)"
    ),
):
    statement = (
        select(Record)
        .options(selectinload(Record.location))
        .where(Record.user_id == current_user.id)
    )

    if visited_from:
        statement = statement.where(Record.visited_at >= visited_from)

    if visited_to:
        statement = statement.where(Record.visited_at <= visited_to)

    if min_rating is not None:
        statement = statement.where(Record.rating >= min_rating)

    if max_rating is not None:
        statement = statement.where(Record.rating <= max_rating)

    if query:
        like = f"%{query.strip().lower()}%"
        statement = statement.where(
            or_(
                func.lower(Record.title).like(like),
                func.lower(Record.notes).like(like),
            )
        )

    statement = statement.order_by(Record.visited_at.desc(), Record.id.desc())
    rows = session.execute(statement).scalars().all()
    return [_to_record_response(record) for record in rows]


@router.patch(
    "/{record_id}",
    response_model=RecordResponse,
    summary="Update a record",
    description="Update a record's title, notes, or rating (owner only)",
)
def update_record(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    updates: RecordUpdate,
    record_id: int = Path(..., ge=1),
):
    record = session.get(Record, record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    if record.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your record")

    changed = False
    if updates.title is not None:
        record.title = _normalize_whitespace(updates.title)
        changed = True

    if updates.notes is not None:
        record.notes = _normalize_whitespace(updates.notes)
        changed = True

    if updates.rating is not None:
        record.rating = int(updates.rating)
        changed = True

    if not changed:
        _ = record.location
        return _to_record_response(record)

    session.add(record)
    session.commit()
    session.refresh(record)
    _ = record.location
    return _to_record_response(record)


@router.delete(
    "/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a record",
    description="Delete a record (owner only)",
)
def delete_record(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    record_id: int = Path(..., ge=1),
):
    record = session.get(Record, record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    if record.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your record")

    session.delete(record)
    session.commit()
    return None


@router.get(
    "/locations",
    response_model=list[LocationResponse],
    summary="Get all locations",
    description="Get all record locations (city, country pairs) from the database (for filters/dropdowns in the frontend)",
)
def get_locations(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    query: str | None = Query(None, description="Search in city or country"),
    city: str | None = Query(None, description="Filter by city"),
    country: str | None = Query(None, description="Filter by country"),
):
    statement = select(Location)

    if query:
        like = f"%{query.strip().lower()}%"
        statement = statement.where(
            or_(
                func.lower(Location.city).like(like),
                func.lower(Location.country).like(like),
            )
        )

    if city:
        statement = statement.where(func.lower(Location.city) == city.strip().lower())

    if country:
        statement = statement.where(
            func.lower(Location.country) == country.strip().lower()
        )

    statement = statement.order_by(
        Location.country.asc(), Location.city.asc(), Location.id.asc()
    )
    return session.execute(statement).scalars().all()
