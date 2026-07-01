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

DEFAULT_BUS_SERVICES = [
    {
        "serviceNo": "PV-101",
        "serviceType": "Palle Velugu",
        "route": "Guntakal - GATES - Gooty",
        "origin": "Guntakal Bus Stand",
        "destination": "Gooty Bus Stand",
        "departure": "06:20",
        "gatesTime": "06:55",
        "arrival": "07:35",
        "frequency": "Daily",
        "fare": 35,
        "platform": "GTL Platform 3",
        "stops": ["Guntakal", "Kasapuram", "GATES Institute", "Gooty"],
        "facilities": ["Ordinary seating", "Student pass accepted", "More village stops"],
        "notes": "Best low-cost morning option for first hour classes.",
    },
    {
        "serviceNo": "PV-114",
        "serviceType": "Palle Velugu",
        "route": "Gooty - GATES - Guntakal",
        "origin": "Gooty Bus Stand",
        "destination": "Guntakal Bus Stand",
        "departure": "07:10",
        "gatesTime": "07:45",
        "arrival": "08:20",
        "frequency": "Daily",
        "fare": 35,
        "platform": "GTY Platform 2",
        "stops": ["Gooty", "Dhone Road Junction", "GATES Institute", "Kasapuram", "Guntakal"],
        "facilities": ["Ordinary seating", "Student pass accepted", "Stops near college gate"],
        "notes": "Useful for students coming from Gooty side.",
    },
    {
        "serviceNo": "PV-132",
        "serviceType": "Palle Velugu",
        "route": "Anantapur - Gooty - GATES - Guntakal",
        "origin": "Anantapur RTC Bus Stand",
        "destination": "Guntakal Bus Stand",
        "departure": "05:50",
        "gatesTime": "08:05",
        "arrival": "08:45",
        "frequency": "Daily",
        "fare": 95,
        "platform": "ATP Platform 6",
        "stops": ["Anantapur", "Pamidi", "Gooty", "GATES Institute", "Guntakal"],
        "facilities": ["Ordinary seating", "Student pass accepted", "Multiple local stops"],
        "notes": "Morning budget service from Anantapur corridor.",
    },
    {
        "serviceNo": "EXP-205",
        "serviceType": "Express",
        "route": "Guntakal - Gooty - Anantapur",
        "origin": "Guntakal Bus Stand",
        "destination": "Anantapur RTC Bus Stand",
        "departure": "07:25",
        "gatesTime": "07:58",
        "arrival": "09:20",
        "frequency": "Daily",
        "fare": 115,
        "platform": "GTL Platform 1",
        "stops": ["Guntakal", "GATES Institute Request Stop", "Gooty", "Pamidi", "Anantapur"],
        "facilities": ["Limited stops", "Faster trip", "Standard seating"],
        "notes": "Preferred for staff and students needing faster ATP connectivity.",
    },
    {
        "serviceNo": "EXP-218",
        "serviceType": "Express",
        "route": "Anantapur - Gooty - GATES - Guntakal",
        "origin": "Anantapur RTC Bus Stand",
        "destination": "Guntakal Bus Stand",
        "departure": "15:25",
        "gatesTime": "16:50",
        "arrival": "17:30",
        "frequency": "Daily",
        "fare": 115,
        "platform": "ATP Platform 4",
        "stops": ["Anantapur", "Pamidi", "Gooty", "GATES Institute Request Stop", "Guntakal"],
        "facilities": ["Limited stops", "Evening return", "Standard seating"],
        "notes": "Useful return service after lab hours.",
    },
    {
        "serviceNo": "DLX-302",
        "serviceType": "Deluxe",
        "route": "Dhone - GATES - Tadipatri",
        "origin": "Dhone Bus Stand",
        "destination": "Tadipatri Bus Stand",
        "departure": "06:45",
        "gatesTime": "08:10",
        "arrival": "10:05",
        "frequency": "Mon-Sat",
        "fare": 145,
        "platform": "DNE Platform 2",
        "stops": ["Dhone", "Gooty", "GATES Institute Request Stop", "Yadiki", "Tadipatri"],
        "facilities": ["Cushioned seating", "Limited stops", "Better comfort"],
        "notes": "Deluxe corridor option for longer travel students.",
    },
    {
        "serviceNo": "DLX-315",
        "serviceType": "Deluxe",
        "route": "Tadipatri - GATES - Gooty - Guntakal",
        "origin": "Tadipatri Bus Stand",
        "destination": "Guntakal Bus Stand",
        "departure": "14:40",
        "gatesTime": "16:25",
        "arrival": "17:05",
        "frequency": "Mon-Sat",
        "fare": 145,
        "platform": "TDP Platform 1",
        "stops": ["Tadipatri", "Yadiki", "GATES Institute Request Stop", "Gooty", "Guntakal"],
        "facilities": ["Cushioned seating", "Limited stops", "Evening return"],
        "notes": "After-college return service for Tadipatri route.",
    },
    {
        "serviceNo": "SL-401",
        "serviceType": "Super Luxury",
        "route": "Guntakal - GATES - Anantapur",
        "origin": "Guntakal Bus Stand",
        "destination": "Anantapur RTC Bus Stand",
        "departure": "08:40",
        "gatesTime": "09:08",
        "arrival": "10:25",
        "frequency": "Daily",
        "fare": 165,
        "platform": "GTL Platform 5",
        "stops": ["Guntakal", "GATES Institute Request Stop", "Gooty", "Anantapur"],
        "facilities": ["Pushback seats", "Limited stops", "Comfort travel"],
        "notes": "Comfort option for visitors, staff and late college arrivals.",
    },
    {
        "serviceNo": "SL-417",
        "serviceType": "Super Luxury",
        "route": "Anantapur - GATES - Guntakal",
        "origin": "Anantapur RTC Bus Stand",
        "destination": "Guntakal Bus Stand",
        "departure": "17:10",
        "gatesTime": "18:32",
        "arrival": "19:05",
        "frequency": "Daily",
        "fare": 165,
        "platform": "ATP Platform 3",
        "stops": ["Anantapur", "Gooty", "GATES Institute Request Stop", "Guntakal"],
        "facilities": ["Pushback seats", "Limited stops", "Evening comfort service"],
        "notes": "Comfort return option after exams and events.",
    },
    {
        "serviceNo": "PV-151",
        "serviceType": "Palle Velugu",
        "route": "Guntakal - GATES - Tadipatri",
        "origin": "Guntakal Bus Stand",
        "destination": "Tadipatri Bus Stand",
        "departure": "12:15",
        "gatesTime": "12:48",
        "arrival": "15:05",
        "frequency": "Daily",
        "fare": 105,
        "platform": "GTL Platform 4",
        "stops": ["Guntakal", "GATES Institute", "Gooty", "Yadiki", "Tadipatri"],
        "facilities": ["Ordinary seating", "Village stops", "Budget fare"],
        "notes": "Mid-day Palle Velugu route for local connectivity.",
    },
    {
        "serviceNo": "DLX-328",
        "serviceType": "Deluxe",
        "route": "Guntakal - GATES - Anantapur",
        "origin": "Guntakal Bus Stand",
        "destination": "Anantapur RTC Bus Stand",
        "departure": "16:35",
        "gatesTime": "17:05",
        "arrival": "18:25",
        "frequency": "Daily",
        "fare": 145,
        "platform": "GTL Platform 2",
        "stops": ["Guntakal", "GATES Institute Request Stop", "Gooty", "Pamidi", "Anantapur"],
        "facilities": ["Cushioned seating", "Limited stops", "Evening trip"],
        "notes": "Evening Deluxe option for ATP side return.",
    },
    {
        "serviceNo": "EXP-240",
        "serviceType": "Express",
        "route": "Gooty - GATES - Tadipatri",
        "origin": "Gooty Bus Stand",
        "destination": "Tadipatri Bus Stand",
        "departure": "09:30",
        "gatesTime": "09:55",
        "arrival": "11:40",
        "frequency": "Daily",
        "fare": 95,
        "platform": "GTY Platform 1",
        "stops": ["Gooty", "GATES Institute Request Stop", "Yadiki", "Tadipatri"],
        "facilities": ["Limited stops", "Standard seating", "Fast route"],
        "notes": "Gooty to Tadipatri express via requested college stop.",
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

COLLEGE_STOP = "GATES Institute of Technology"

PLACE_ALIASES = {
    "gates institute of technology": "GATES Institute of Technology",
    "gates institute": "GATES Institute of Technology",
    "gates": "GATES Institute of Technology",
    "college": "GATES Institute of Technology",
    "guntakal": "Guntakal",
    "guntakal bus stand": "Guntakal",
    "gooty": "Gooty",
    "gooty bus stand": "Gooty",
    "anantapur": "Anantapur",
    "anantapur rtc bus stand": "Anantapur",
    "tadipatri": "Tadipatri",
    "tadipatri bus stand": "Tadipatri",
    "dhone": "Dhone",
    "dhone bus stand": "Dhone",
    "yadiki": "Yadiki",
    "pamidi": "Pamidi",
    "kasapuram": "Kasapuram",
}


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

    @property
    def services(self):
        return self.db["bus_services"] if self.db is not None else None

    def ensure_seed_data(self):
        if self.routes.count_documents({}) == 0:
            now = utc_now()
            self.routes.insert_many([{**route, "createdAt": now, "updatedAt": now} for route in DEFAULT_ROUTES])
        if self.services.count_documents({}) == 0:
            now = utc_now()
            self.services.insert_many([{**service, "createdAt": now, "updatedAt": now} for service in DEFAULT_BUS_SERVICES])
        if self.requests.count_documents({}) == 0:
            now = utc_now()
            self.requests.insert_many([{**entry, "createdAt": now, "updatedAt": now} for entry in DEFAULT_REQUESTS])

    def ensure_memory_seed_data(self):
        now = utc_now()
        self.memory_routes = [{**route, "id": str(uuid4()), "createdAt": now, "updatedAt": now} for route in DEFAULT_ROUTES]
        self.memory_services = [{**service, "id": str(uuid4()), "createdAt": now, "updatedAt": now} for service in DEFAULT_BUS_SERVICES]
        self.memory_requests = [{**entry, "id": str(uuid4()), "createdAt": now, "updatedAt": now} for entry in DEFAULT_REQUESTS]

    def list_routes(self):
        if self.mode == "mongodb":
            return [serialize_document(item) for item in self.routes.find({}).sort("code", 1)]
        return [serialize_document(item) for item in sorted(self.memory_routes, key=lambda item: item["code"])]

    def list_services(self):
        if self.mode == "mongodb":
            return [serialize_document(item) for item in self.services.find({}).sort([("route", 1), ("departure", 1)])]
        return [serialize_document(item) for item in sorted(self.memory_services, key=lambda item: (item["route"], item["departure"]))]

    def list_places(self):
        places = {COLLEGE_STOP}
        for service in self.list_services():
            places.update(stop_order(service))
            places.add(normalize_stop(service.get("origin")))
            places.add(normalize_stop(service.get("destination")))
        return sorted(place for place in places if place and place != COLLEGE_STOP)

    def plan_trip(self, payload):
        native_place = normalize_place(payload.get("nativePlace"))
        direction = clean(payload.get("direction"), 40) or "college_to_home"
        requested_time = clean(payload.get("time"), 20)
        requested_minutes = minutes_from_time(requested_time)
        if not native_place:
            raise ValueError("Native place is required")
        if direction not in {"college_to_home", "home_to_college"}:
            raise ValueError("Direction must be college_to_home or home_to_college")

        if direction == "college_to_home":
            source, destination = COLLEGE_STOP, native_place
        else:
            source, destination = native_place, COLLEGE_STOP

        results = []
        for service in self.list_services():
            result = build_planner_result(service, source, destination, requested_minutes)
            if result:
                results.append(result)

        return {
            "nativePlace": native_place,
            "direction": direction,
            "requestedTime": time_from_minutes(requested_minutes),
            "from": source,
            "to": destination,
            "results": sorted(results, key=lambda item: (item["waitMinutes"], item["boardTime"]))[:8],
        }

    def service_summary(self):
        services = self.list_services()
        counts = {}
        for service in services:
            service_type = service.get("serviceType") or "Other"
            counts[service_type] = counts.get(service_type, 0) + 1
        return counts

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
            "serviceCount": len(self.list_services()),
            "serviceTypes": self.service_summary(),
            "mode": self.mode,
            "databaseReady": self.mode == "mongodb",
            "databaseError": self.error,
        }


def clean(value, max_length=500):
    return str(value or "").strip()[:max_length]


def digits(value):
    return "".join(char for char in str(value or "") if char.isdigit())


def minutes_from_time(value):
    try:
        hour, minute = str(value or "").split(":")[:2]
        return int(hour) * 60 + int(minute)
    except (TypeError, ValueError):
        raise ValueError("Time must be in HH:MM format")


def time_from_minutes(value):
    value = value % (24 * 60)
    return f"{value // 60:02d}:{value % 60:02d}"


def normalize_place(value):
    text = clean(value, 120).lower()
    if not text:
        return ""
    if text in PLACE_ALIASES:
        return PLACE_ALIASES[text]
    for key, place in PLACE_ALIASES.items():
        if key in text:
            return place
    return clean(value, 120)


def normalize_stop(value):
    text = str(value or "").lower()
    if "gates" in text or "college" in text:
        return COLLEGE_STOP
    for key, place in PLACE_ALIASES.items():
        if key in text:
            return place
    return clean(value, 120)


def stop_order(service):
    stops = [normalize_stop(stop) for stop in service.get("stops", [])]
    compact = []
    for stop in stops:
        if stop and stop not in compact:
            compact.append(stop)
    return compact


def stop_time_for(service, stop):
    stop = normalize_place(stop)
    origin = normalize_stop(service.get("origin"))
    destination = normalize_stop(service.get("destination"))
    if stop == COLLEGE_STOP:
        return service.get("gatesTime")
    if stop == origin:
        return service.get("departure")
    if stop == destination:
        return service.get("arrival")
    return ""


def build_planner_result(service, source, destination, requested_minutes):
    source_time = stop_time_for(service, source)
    destination_time = stop_time_for(service, destination)
    if not source_time:
        return None

    source_minutes = minutes_from_time(source_time)
    wait_minutes = (source_minutes - requested_minutes) % (24 * 60)
    if wait_minutes > 12 * 60:
        return None

    stops = stop_order(service)
    try:
        source_index = stops.index(source)
        destination_index = stops.index(destination)
    except ValueError:
        return None
    if source_index >= destination_index:
        return None

    return {
        "serviceNo": service.get("serviceNo"),
        "serviceType": service.get("serviceType"),
        "route": service.get("route"),
        "from": source,
        "to": destination,
        "boardTime": source_time,
        "dropTime": destination_time or "Route stop",
        "waitMinutes": wait_minutes,
        "fare": service.get("fare"),
        "platform": service.get("platform"),
        "frequency": service.get("frequency"),
        "stops": stops[source_index : destination_index + 1],
        "facilities": service.get("facilities", []),
        "notes": service.get("notes"),
    }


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

    @app.get("/api/services")
    def services():
        return jsonify({"success": True, "services": store.list_services(), "serviceTypes": store.service_summary()})

    @app.get("/api/places")
    def places():
        return jsonify({"success": True, "places": store.list_places()})

    @app.get("/api/planner")
    def planner():
        try:
            trip = store.plan_trip(request.args)
            return jsonify({"success": True, "trip": trip})
        except ValueError as exc:
            return jsonify({"success": False, "message": str(exc)}), 400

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
