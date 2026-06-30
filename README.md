# GATES APSRTC Bus Stop Request Portal

Flask + MongoDB web app for APSRTC bus stop requests around GATES Institute of Technology on the Guntakal, Gooty, Anantapur and Tadipatri corridor.

## Features

- Responsive frontend with route-wise APSRTC bus timings.
- Palle Velugu, Express, Deluxe and Super Luxury service details.
- GATES Institute request-stop time, departure, arrival, fare, platform, stops and facilities.
- Request form, route snapshot, stats and searchable dashboard.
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
- `GET /api/requests`
- `POST /api/requests`
- `PATCH /api/requests/<id>/status`

## Deploy on Render

Use `render.yaml`, set `MONGO_URI` in Render environment variables, and deploy from the `main` branch.
