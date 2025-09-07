# Database Schema (PostgreSQL)

- Three tables: **users**, **locations**, and **records**.
- All IDs are integer primary keys with auto-increment.
- Timestamps use `timestamptz` (timestamp with time zone; stored in UTC).

## users

| Column     | Type                       | Null | Default  | Description                       |
| ---------- | -------------------------- | ---- | -------- | --------------------------------- |
| id         | integer (PK)               | NO   | identity | Unique user identifier.           |
| email      | character varying (UNIQUE) | NO   | —        | User email.                       |
| name       | character varying          | NO   | —        | User name.                        |
| password   | character varying          | NO   | —        | User password (hased).            |
| created_at | timestamptz                | NO   | `now()`  | Account creation timestamp (UTC). |

**Notes**

- Uniqueness: `UNIQUE (email)`.
- Passwords are hashed via bcrypt in the application layer before insert.

## locations

| Column  | Type              | Null | Default  | Description                            |
| ------- | ----------------- | ---- | -------- | -------------------------------------- |
| id      | integer (PK)      | NO   | identity | Unique location identifier.            |
| city    | character varying | NO   | —        | City name.                             |
| country | character varying | NO   | —        | Country name.                          |
| lat     | double precision  | NO   | —        | Latitude (from Open-Meteo geocoding).  |
| lon     | double precision  | NO   | —        | Longitude (from Open-Meteo geocoding). |

**Notes**

- **Reuses** an existing row on exact case-insensitive match of `(city, country)`; otherwise inserts a new one.

## records

| Column      | Type             | Null | Default  | Description                                                                            |
| ----------- | ---------------- | ---- | -------- | -------------------------------------------------------------------------------------- |
| id          | integer (PK)     | NO   | identity | Unique record identifier.                                                              |
| user_id     | integer (FK)     | NO   | —        | Id of user who created this record.                                                    |
| location_id | integer (FK)     | NO   | —        | Id of the location this record refers to.                                              |
| title       | text             | NO   | —        | Title of the travel journal.                                                           |
| visited_at  | date             | NO   | —        | Visit date.                                                                            |
| rating      | smallint         | NO   | —        | Rating 1–5.                                                                            |
| notes       | text             | NO   | —        | Notes/journal content.                                                                 |
| elevation   | double precision | YES  | —        | Elevation in meters (from weather API; nullable if unavailable).                       |
| temp        | double precision | YES  | —        | Mean temperature in °C for the visit date (from weather API; nullable if unavailable). |
| wind_speed  | double precision | YES  | —        | Max wind speed km/h for the visit date (from weather API; nullable if unavailable).    |
| created_at  | timestamptz      | NO   | `now()`  | Record creation timestamp (UTC).                                                       |
| updated_at  | timestamptz      | NO   | `now()`  | Last update timestamp (UTC); auto-updated on change.                                   |

**Notes**

- Foreign keys:
  - `user_id → users(id) ON DELETE CASCADE` (delete a user → their records are removed).
  - `location_id → locations(id) ON DELETE RESTRICT` (prevent deleting a location in use).
- Rating range:
  - `CHECK (rating BETWEEN 1 AND 5)`.
- Weather fields (`elevation`, `temp`, `wind_speed`) are **best-effort snapshots** fetched at create time from Open-Meteo Archive; may be `NULL`.

## Relationships

- **users - records (one-to-many)**  
  Each record belongs to exactly one user; deleting a user cascades to their records.

- **locations - records (one-to-many)**  
  Each record points to one location; a location can be reused by many records. Locations in use cannot be deleted (`RESTRICT`).
