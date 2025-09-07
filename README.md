# Travel Journal

A full-stack travel journaling application that lets users record trips/places they visit. Each record stores the location (city/country → lat/lon resolved automatically) and a small weather snapshot (elevation, mean temp °C, max wind kph) for the visit date.

## Architecture

- **Backend:** FastAPI (/backend)
- **Frontend:** Next.js (/frontend/web)
- **External services:** Open-Meteo
  - Historical weather
  - Geocoding

## Backend

### Technology Stack

- FastAPI (Python 3.11+)
- SQLAlchemy 2.0 ORM
- PostgreSQL (psycopg)
- OAuth2 + JWT
- Pydantic v2
- httpx (external API calls)

### Key Features

- OAuth2 + JWT authentication and authorization.
- Travel journal/records CRUD with owner checks
- Additional location and weather information via external 3rd party API
- Clear validation and error responses

### Database Schemas

- [Database documentations](backend/docs/database.md)

### API Endpoints

- [API documentations](backend/docs/api.md)

### Configuration Requirements

Create a `.env` file inside the `/backend` directory with:

```env
DATABASE_URL=your_postgresql_database_url
JWT_SECRET=your_jwt_secret
JWT_EXPIRES_MIN=your_jwt_expires_min
```

## Frontend (WIP)

### Technology Stack

- Next.js
- TypeScript
- React Query
- Zod
- shadcn/ui
- Tailwind CSS
- React Hook Form

## Getting Started

### Backend Setup

1. Navigate into the backend directory:

   ```bash
   cd backend
   ```

2. Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

3. Activate the virtual enviroment:

   Window:

   ```bash
   .venv\Scripts\Activate.ps1
   ```

   macOS/Linux:

   ```bash
    source .venv/bin/activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Run backend:

   ```bash
   uvicorn main:app --reload --env-file .env
   ```

The backend API will be available and accessible at `http://localhost:8000/docs`

### Frontend Setup (WIP)

1. Navigate to the frontend/web directory:

   ```bash
   cd frontend/web
   ```

2. Install dependencies:
   ```bash
   npm install
   ```
3. Run the development server:
   ```bash
   npm run dev
   ```

The frontend devlopment server will be available and accessible at `http://localhost:3000`
