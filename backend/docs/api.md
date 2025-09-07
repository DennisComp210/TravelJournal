# API Endpoints

- Please see http://localhost:8000/docs for details after setting up and running the backend locally.

## Authentication

- **POST** `auth/signup` — New user signup.
- **POST** `auth/login` — User login.
- **GET** `auth/me` — Get currently login user.

## Records

- **POST** `records` — Create new record.
- **GET** `/records` — Get all records.
- **GET** `/records/mine` — Get all records for the current user.
- **PATCH** `/records/{record_id}` — Update a record.
- **DELETE** `/records/{record_id}` — Delete a record.
- **GET** `/records/locations` — Get all locations.
