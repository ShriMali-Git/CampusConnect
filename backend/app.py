import os
from uuid import UUID

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from postgrest import APIError
from supabase import Client, create_client

load_dotenv()

app = Flask(__name__)

supabase_url = os.environ.get("SUPABASE_URL")
supabase_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY")
if not supabase_url or not supabase_key:
    raise RuntimeError("SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY must be set")

supabase: Client = create_client(supabase_url, supabase_key)


@app.after_request
def add_cors_headers(response):
    # Public API: allow browser clients from any origin, without credentials.
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


@app.errorhandler(APIError)
def handle_database_error(error):
    return jsonify({"error": "Database request failed", "details": error.message}), 500


def valid_uuid(value):
    try:
        return str(UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        return None


@app.get("/")
def index():
    return jsonify({"message": "CampusConnect API", "endpoints": [
        "GET /api/events",
        "GET /api/events/<id>",
        "POST /api/registrations",
        "GET /api/me/registrations?user_id=<uuid>",
        "GET /api/events/<id>/registrations",
    ]})


@app.get("/api/events")
def list_events():
    rows = supabase.table("events").select("*").execute().data
    return jsonify(rows)


@app.get("/api/events/<event_id>")
def get_event(event_id):
    event_id = valid_uuid(event_id)
    if not event_id:
        return jsonify({"error": "event id must be a valid UUID"}), 400

    rows = (supabase.table("events").select("*").eq("id", event_id)
            .limit(1).execute().data)
    if not rows:
        return jsonify({"error": "Event not found"}), 404
    return jsonify(rows[0])


@app.post("/api/registrations")
def create_registration():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    user_id = valid_uuid(payload.get("user_id"))
    event_id = valid_uuid(payload.get("event_id"))
    if not user_id or not event_id:
        return jsonify({"error": "user_id and event_id must be valid UUIDs"}), 400

    event_rows = (supabase.table("events").select("id,capacity")
                  .eq("id", event_id).limit(1).execute().data)
    if not event_rows:
        return jsonify({"error": "Event not found"}), 404

    existing = (supabase.table("registrations").select("id")
                .eq("user_id", user_id).eq("event_id", event_id)
                .limit(1).execute().data)
    if existing:
        return jsonify({"error": "User is already registered for this event"}), 409

    capacity = event_rows[0].get("capacity")
    if capacity is not None:
        registrations = (supabase.table("registrations").select("id", count="exact")
                         .eq("event_id", event_id).execute())
        if registrations.count is not None and registrations.count >= capacity:
            return jsonify({"error": "Event is at capacity"}), 409

    created = (supabase.table("registrations")
               .insert({"user_id": user_id, "event_id": event_id})
               .execute().data)
    return jsonify(created[0] if created else {}), 201


@app.get("/api/me/registrations")
def current_user_registrations():
    user_id = valid_uuid(request.args.get("user_id"))
    if not user_id:
        return jsonify({"error": "A valid user_id query parameter is required"}), 400

    rows = (supabase.table("registrations").select("*")
            .eq("user_id", user_id).execute().data)
    return jsonify(rows)


@app.get("/api/events/<event_id>/registrations")
def event_registrations(event_id):
    event_id = valid_uuid(event_id)
    if not event_id:
        return jsonify({"error": "event id must be a valid UUID"}), 400

    rows = (supabase.table("registrations").select("*")
            .eq("event_id", event_id).execute().data)
    return jsonify(rows)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
