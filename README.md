# CampusConnect API

A Flask API backed by Supabase. The service reads its database connection from environment variables and is configured for deployment on Render.

## API routes

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/events` | List events |
| GET | `/api/events/<id>` | Get one event |
| POST | `/api/registrations` | Register a user for an event |
| GET | `/api/me/registrations?user_id=<uuid>` | List one user's registrations |
| GET | `/api/events/<id>/registrations` | List registrations for an event |

Registration creation expects JSON with `user_id` and `event_id`, both UUIDs.

## Run locally

Use Python 3.11 or newer. Create `backend/.env` from `backend/.env.example`, then set the Supabase project URL and publishable key. Install and run:

```sh
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

The API listens on port 5000 by default. Set `PORT` to override it.

## Deploy to Render

1. Push this project to a GitHub repository. Do not commit `.env` or the local `venv` directory.
2. In Render, create a new Blueprint instance from the repository and use the included `render.yaml`.
3. Set `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` when Render prompts for them, then deploy.

Render runs `gunicorn app:app` from `backend/`. The root route (`/`) is the health check.

## Supabase access

This API intentionally has no application authentication or authorization and allows CORS requests from any origin. Requests that use the publishable key still obey Supabase Row Level Security (RLS). Configure database policies to permit the intended anonymous reads and registration inserts, or database calls will fail. Never put a Supabase secret or service-role key in this repository or in browser code.
