import os
from datetime import datetime, timezone
from uuid import uuid4

from bson import ObjectId
from flask import Flask, jsonify, render_template, request
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import PyMongoError, ServerSelectionTimeoutError


DEFAULT_ROUTES = [
    {
        "code": "GTL-GTY-ATP",
        "name": "Guntakal - Gooty - Anantapur",
        "origin": "Guntakal",
        "via": ["GATES Institute of Technology", "Gooty", "Pamidi"],
        "destination": "Anantapur",
        "firstBus": "06:10",
        "lastBus": "20:30",
        "frequency": "Every 35-45 minutes",
        "status": "Active",
    },
    {
        "code": "GTL-GATES-GTY",
        "name": "Guntakal - GATES - Gooty",
        "origin": "Guntakal",
        "via": ["GATES Institute of Technology", "Dhone Road Junction"],
        "destination": "Gooty",
        "firstBus": "07:00",
        "lastBus": "18:45",
        "frequency": "College peak trips",
        "status": "Requested",
    },
    {
        "code": "DNE-GATES-TDP",
        "name": "Dhone - GATES - Tadipatri",
        "origin": "Dhone",
        "via": ["GATES Institute of Technology", "Gooty", "Yadiki"],
        "destination": "Tadipatri",
        "firstBus": "06:30",
        "lastBus": "19:15",
        "frequency": "Every 60 minutes",
        "status": "Planning",
    },
]

DEFAULT_REQUESTS = [
    {
        "studentName": "GATES Transport Cell",
        "role": "College Admin",
        "phone": "9494705353",
        "route": "Guntakal - GATES - Gooty",
        "busStop": "GATES Institute of Technology Main Gate",
        "direction": "Both directions",
        "timing": "07:30 AM and 04:40 PM",
        "priority": "High",
        "reason": "Student pickup and drop safety at the college gate.",
        "status": "Under Review",
    },
    {
        "studentName": "CSP Student Group",
        "role": "Students",
        "phone": "9494705353",
        "route": "Anantapur - Gooty - GATES",
        "busStop": "GATES Institute of Technology Main Gate",
        "direction": "Anantapur to GATES",
        "timing": "08:30 AM",
        "priority": "Medium",
        "reason": "Morning college arrival connection for Anantapur side students.",
        "status": "Submitted",
    },
]


def utc_now():
    return datetime.now(timezone.utc)


def serialize_document(document):
    item = dict(document)
    if "_id" in item:
        item["id"] = str(item.pop("_id"))
    for key in ("createdAt", "updatedAt"):
        if isinstance(item.get(key), datetime):
            item[key] = item[key].isoformat()
    return item


class TransportStore:
    def __init__(self):
        self.client = None
        self.db = None
        self.memory_routes = []
        self.memory_requests = []
        self.mode = "memory"
        self.error = ""

        mongo_uri = os.getenv("MONGO_URI") or os.getenv("MONGODB_URI")
        db_name = os.getenv("MONGO_DB_NAME", "gates_bus_transport")
        if mongo_uri:
            try:
                self.client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2500)
                self.client.admin.command("ping")
                self.db = self.client[db_name]
                self.mode = "mongodb"
                self.ensure_seed_data()
                return
            except (PyMongoError, ServerSelectionTimeoutError) as exc:
                self.error = str(exc)

        self.ensure_memory_seed_data()

    @property
    def routes(self):
        return self.db["routes"] if self.db is not None else None

    @property
    def requests(self):
        return self.db["bus_stop_requests"] if self.db is not None else None

    def ensure_seed_data(self):
        if self.routes.count_documents({}) == 0:
            now = utc_now()
            self.routes.insert_many([{**route, "createdAt": now, "updatedAt": now} for route in DEFAULT_ROUTES])
        if self.requests.count_documents({}) == 0:
            now = utc_now()
            self.requests.insert_many([{**entry, "createdAt": now, "updatedAt": now} for entry in DEFAULT_REQUESTS])

    def ensure_memory_seed_data(self):
        now = utc_now()
        self.memory_routes = [{**route, "id": str(uuid4()), "createdAt": now, "updatedAt": now} for route in DEFAULT_ROUTES]
        self.memory_requests = [{**entry, "id": str(uuid4()), "createdAt": now, "updatedAt": now} for entry in DEFAULT_REQUESTS]

    def list_routes(self):
        if self.mode == "mongodb":
            return [serialize_document(item) for item in self.routes.find({}).sort("code", 1)]
        return [serialize_document(item) for item in sorted(self.memory_routes, key=lambda item: item["code"])]

    def list_requests(self):
        if self.mode == "mongodb":
            return [serialize_document(item) for item in self.requests.find({}).sort("createdAt", -1)]
        return [serialize_document(item) for item in sorted(self.memory_requests, key=lambda item: item["createdAt"], reverse=True)]

    def create_request(self, payload):
        now = utc_now()
        document = {
            "studentName": clean(payload.get("studentName"), 80),
            "role": clean(payload.get("role"), 60),
            "phone": digits(payload.get("phone"))[:10],
            "route": clean(payload.get("route"), 120),
            "busStop": clean(payload.get("busStop"), 140),
            "direction": clean(payload.get("direction"), 80),
            "timing": clean(payload.get("timing"), 80),
            "priority": clean(payload.get("priority"), 20) or "Medium",
            "reason": clean(payload.get("reason"), 600),
            "status": "Submitted",
            "createdAt": now,
            "updatedAt": now,
        }
        validate_request(document)

        if self.mode == "mongodb":
            inserted = self.requests.insert_one(document)
            document["_id"] = inserted.inserted_id
        else:
            document["id"] = str(uuid4())
            self.memory_requests.insert(0, document)
        return serialize_document(document)

    def update_status(self, request_id, status):
        allowed = {"Submitted", "Under Review", "Approved", "Scheduled", "Rejected"}
        next_status = clean(status, 30)
        if next_status not in allowed:
            raise ValueError("Invalid status")

        if self.mode == "mongodb":
            if not ObjectId.is_valid(request_id):
                raise LookupError("Request not found")
            result = self.requests.find_one_and_update(
                {"_id": ObjectId(request_id)},
                {"$set": {"status": next_status, "updatedAt": utc_now()}},
                return_document=ReturnDocument.AFTER,
            )
            if not result:
                raise LookupError("Request not found")
            return serialize_document(result)

        for item in self.memory_requests:
            if item["id"] == request_id:
                item["status"] = next_status
                item["updatedAt"] = utc_now()
                return serialize_document(item)
        raise LookupError("Request not found")

    def stats(self):
        requests = self.list_requests()
        total = len(requests)
        approved = len([item for item in requests if item.get("status") in {"Approved", "Scheduled"}])
        review = len([item for item in requests if item.get("status") == "Under Review"])
        high = len([item for item in requests if item.get("priority") == "High"])
        return {
            "totalRequests": total,
            "approvedOrScheduled": approved,
            "underReview": review,
            "highPriority": high,
            "routeCount": len(self.list_routes()),
            "mode": self.mode,
            "databaseReady": self.mode == "mongodb",
            "databaseError": self.error,
        }


def clean(value, max_length=500):
    return str(value or "").strip()[:max_length]


def digits(value):
    return "".join(char for char in str(value or "") if char.isdigit())


def validate_request(document):
    required = ["studentName", "phone", "route", "busStop", "direction", "timing", "reason"]
    missing = [field for field in required if not document.get(field)]
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")
    if len(document["phone"]) != 10:
        raise ValueError("Phone number must contain 10 digits")
    if document["priority"] not in {"Low", "Medium", "High"}:
        raise ValueError("Priority must be Low, Medium, or High")


def create_app():
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False
    store = TransportStore()

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/api/health")
    def health():
        return jsonify({"success": True, "status": "ok", "storeMode": store.mode})

    @app.get("/api/stats")
    def stats():
        return jsonify({"success": True, "stats": store.stats()})

    @app.get("/api/routes")
    def routes():
        return jsonify({"success": True, "routes": store.list_routes()})

    @app.get("/api/requests")
    def requests_list():
        return jsonify({"success": True, "requests": store.list_requests()})

    @app.post("/api/requests")
    def requests_create():
        try:
            created = store.create_request(request.get_json(silent=True) or {})
            return jsonify({"success": True, "request": created}), 201
        except ValueError as exc:
            return jsonify({"success": False, "message": str(exc)}), 400
        except PyMongoError as exc:
            return jsonify({"success": False, "message": f"Database error: {exc}"}), 502

    @app.patch("/api/requests/<request_id>/status")
    def requests_status(request_id):
        try:
            updated = store.update_status(request_id, (request.get_json(silent=True) or {}).get("status"))
            return jsonify({"success": True, "request": updated})
        except (ValueError, TypeError) as exc:
            return jsonify({"success": False, "message": str(exc)}), 400
        except LookupError as exc:
            return jsonify({"success": False, "message": str(exc)}), 404

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
