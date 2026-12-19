# RentLedger

A minimal, server-rendered apartment rental management platform built with **Django**, **SQLite**, **HTML**, and a responsive **Kerala-inspired kasavu light-mode CSS** theme (no React, no custom JavaScript, no Node/Express).

## Features

- **Public Listings (`/`)**: Photo-backed apartment cards across Kerala with rupee (`₹`) pricing, server-side search and filters (`location`, `max_price`, `beds`), and quick city filter chips.
- **Property Details (`/properties/<id>/`)**: Full image, layout specs, description, owner info, and role-aware action sidebar.
- **Email & Password Auth (`accounts` app)**: Session-based registration, login with `?next=` redirect support, logout, profile management (`full_name`, `phone`, `email`), and password change.
- **Google OAuth 2.0 Sign-In**: Powered by `django-allauth` (social-only URLs — no extra allauth `/email/` or `/password/reset/` routes) configured via `.env` (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`). New Google accounts are created as `Tenant` users with verified emails.
- **Tenant Workflow**: One-click **Request Rental** on listings (hidden for landlords and guests), database-level duplicate-request guard, request status tracking, and cancellation for pending requests (`/my-requests/`).
- **Landlord Workflow**: Scoped dashboard (`/dashboard/`) showing only owned listings and incoming requests (`403 Forbidden` for other users), full listing CRUD (`/properties/new/`, `/properties/<id>/edit/`, `/properties/<id>/delete/`), and Accept/Reject actions.
- **Environment Config**: Managed with `python-decouple` reading from `.env`.

## Project Structure

```text
rentledger-django/
├── config/          # Django settings (python-decouple) and root URLs
├── accounts/        # Register, login, logout, Google OAuth (django-allauth adapter), profile, password
├── rentals/         # User, Property, RentalRequest models, views, admin, seed command
├── templates/       # Server-rendered HTML templates (base, accounts, rentals)
├── static/          # Single responsive CSS file and local apartment photography
├── .env.example     # Environment variable template
├── manage.py
├── pyproject.toml
└── uv.lock
```

## Setup with `uv`

1. **Create `.env` from the example template**:

   ```bash
   cp .env.example .env
   ```

   Update `SECRET_KEY` with a strong random value (you can generate one with `uv run python -c "import secrets; print(secrets.token_urlsafe(50))"`).

2. **Create virtual environment and install dependencies**:

   ```bash
   uv venv
   uv sync
   ```

3. **Run migrations**:

   ```bash
   uv run python manage.py migrate
   ```

4. **Seed sample Kerala listings and demo accounts**:

   ```bash
   uv run python manage.py seed
   ```

5. **Collect static files and start the server**:

   ```bash
   uv run python manage.py collectstatic --noinput
   uv run python manage.py runserver
   ```

Open `http://127.0.0.1:8000/`.

## Demo Accounts (from `seed`)

| Role | Email | Password |
| --- | --- | --- |
| Landlord | `landlord@example.com` | `demo12345` |
| Tenant | `tenant@example.com` | `demo12345` |

Create an admin account with:

```bash
uv run python manage.py createsuperuser
```

## Google OAuth Setup (Optional)

1. In Google Cloud Console, create an **OAuth 2.0 Client ID** (Web application).
2. Add the authorized origin and redirect URI:
   - **Authorised JavaScript origin**: `http://127.0.0.1:8000`
   - **Authorised redirect URI**: `http://127.0.0.1:8000/accounts/google/callback/`
3. Fill these keys in `.env`:

   ```env
   GOOGLE_CLIENT_ID=your-google-client-id.apps.googleusercontent.com
   GOOGLE_CLIENT_SECRET=your-google-client-secret
   ```

4. Restart `uv run python manage.py runserver`. While your OAuth consent screen is in **Testing** mode, add your email under **Test users**.

## Key Routes

| Route | Access | Description |
| --- | --- | --- |
| `/` | Public | Browse and filter listings |
| `/properties/<id>/` | Public | Listing detail and role-aware actions |
| `/accounts/register/` | Guests | Create a Tenant or Landlord account |
| `/accounts/login/` | Guests | Sign in with email/password or Google |
| `/accounts/google/login/` | Guests | Start Google OAuth 2.0 sign-in (`django-allauth`) |
| `/accounts/google/callback/` | Public | Google OAuth 2.0 callback |
| `/accounts/google/cancelled/` | Public | Cancelled Google sign-in redirect |
| `/accounts/logout/` | Authenticated (`POST`) | Sign out |
| `/accounts/profile/` | `@login_required` | View stats and edit profile details |
| `/accounts/password/` | `@login_required` | Change password |
| `/my-requests/` | Tenant only | Track and cancel pending requests |
| `/dashboard/` | Landlord only | Manage owned listings and requests |
| `/properties/new/` | Landlord only | Create a new apartment listing |
| `/properties/<id>/edit/` | Owning Landlord | Edit an owned listing |
| `/properties/<id>/delete/` | Owning Landlord (`POST`) | Delete an owned listing |
| `/requests/<id>/<action>/` | Owning Landlord (`POST`) | Accept or reject a rental request |
| `/admin/` | Superuser | Django Admin |

## Tech Stack

- Python & Django (`AUTH_USER_MODEL = 'rentals.User'`)
- `django-allauth` (social-only Google OAuth 2.0)
- `python-decouple` for `.env` configuration
- `uv` for virtual environment and dependency management
- SQLite via Django ORM
- Server-rendered Django templates & vanilla CSS
