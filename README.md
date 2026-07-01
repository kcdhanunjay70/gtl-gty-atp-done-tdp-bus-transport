# GATES Student APSRTC Bus Planner

Flask + MongoDB web app for students to find APSRTC buses between GATES Institute of Technology and their native places on the Guntakal, Gooty, Anantapur and Tadipatri corridor.

## Features

- Time-based planner for College to Native Place and Native Place to College trips.
- Palle Velugu, Express, Deluxe and Super Luxury service details with fare.
- GATES Institute request-stop time, departure, arrival, fare, platform, stops and facilities.
- Missing timing / route need form, route snapshot, stats and searchable dashboard.
- Flask REST API for routes, requests, request creation and status updates.
- MongoDB persistence using `MONGO_URI`.
- In-memory demo fallback when MongoDB is not configured, so the app still runs locally.
- Render deployment config and GitHub Actions CI.

## Local Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000`.

## Environment Variables

- `MONGO_URI`: MongoDB Atlas or local MongoDB connection string.
- `MONGO_DB_NAME`: database name, default `gates_bus_transport`.
- `PORT`: server port, provided automatically by Render.

## API

- `GET /api/health`
- `GET /api/stats`
- `GET /api/routes`
- `GET /api/services`
- `GET /api/places`
- `GET /api/planner?nativePlace=Guntakal&direction=college_to_home&time=16:30`
- `GET /api/requests`
- `POST /api/requests`
- `PATCH /api/requests/<id>/status`

## Deploy on Render

Use `render.yaml`, set `MONGO_URI` in Render environment variables, and deploy from the `main` branch.
