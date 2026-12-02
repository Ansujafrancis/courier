# 📦 SwiftCourier – Courier Management System
Combined **DBMS + Full Stack** project · Django · SQLite · HTML/CSS/JavaScript

## Features
| Role | What they can do |
|------|------------------|
| **Customer** | Register / login · book a courier (live fare estimate via **fetch/AJAX**) · **view only their own bookings** · open the tracking page · *cannot edit or delete – must contact the admin* |
| **Admin** (staff user) | Dashboard · view / **edit / delete every booking and every customer** · create bookings for customers · **change status** (Booked → Picked up → **In transit** → Out for delivery → **Delivered**, or Cancelled) from a dropdown (**AJAX**) · mark payments paid |

Security: login/logout, `@admin_required` server-side role check (customers get HTTP 403), customers can only query their own
rows, CSRF tokens on every form, Django validators + ModelForms, success/error messages.

**Tracking page** (`/track/<tracking number>/`) shows the data of 7 tables: `booking`, `customer_profile`, `branch`,
`service_type`, `booking_add_on`/`add_on`, `payment`, `tracking_event` (each section is labelled with its table name),
plus a progress bar.

## Database – 8 application tables
`branch`, `customer_profile`, `service_type`, `add_on`, `booking`, `booking_add_on` (junction, many-to-many), `payment`, `tracking_event`.
ER diagram, relational schema, constraints and 1NF–3NF explanation: **`docs/DATABASE_DESIGN.md`** (image: `docs/ER_Diagram.png`).

## Setup (Windows / VS Code)
Needs Python 3.10+ (check with `python --version`).

```bash
# 1. open the project folder in VS Code, then open Terminal > New Terminal
python -m venv venv
venv\Scripts\activate            # macOS/Linux:  source venv/bin/activate
pip install -r requirements.txt

# 2. create the tables in db.sqlite3
python manage.py makemigrations
python manage.py migrate

# 3. (optional but recommended) demo admin, customers, bookings
python manage.py seed_data

# 4. run
python manage.py runserver
```
Open <http://127.0.0.1:8000/>

| Login | Username | Password |
|-------|----------|----------|
| Admin | `admin` | `Admin@123` |
| Customers | `rahul_k`, `priya_s`, `amit_v` | `Customer@123` |

No seed data? Create the admin yourself with `python manage.py createsuperuser`, register customers on `/register/`,
and add branches/services/add-ons at <http://127.0.0.1:8000/admin/> (Django admin) – bookings need at least 2 branches and 1 service.

## DB Browser for SQLite (SQL practice)
1. Back up first: copy `db.sqlite3` → `db_backup.sqlite3`.
2. DB Browser → **Open Database** → choose the **same `db.sqlite3`** in the project folder.
3. **Execute SQL** tab → paste queries from **`sql/queries.sql`** (12 numbered queries + constraint & DDL demos) → run with `Ctrl+Enter`.
4. After every INSERT / UPDATE / DELETE press **`Ctrl+S` (Write Changes)** – the change is then visible in the web app
   (refresh the page) – and so is the reverse: bookings made in the app appear in DB Browser after **F5 / Refresh**.
5. Don't ALTER/DROP Django's tables; schema changes go through `makemigrations` + `migrate` only.

## Project structure
```
courier_management/
├── manage.py
├── requirements.txt
├── courier_project/        settings.py, urls.py, wsgi.py
├── couriers/               the app
│   ├── models.py           8 tables + constraints
│   ├── forms.py            ModelForms / validation
│   ├── views.py  urls.py   CRUD, tracking, AJAX endpoints
│   ├── decorators.py       admin_required (role check)
│   ├── admin.py            Django admin registration
│   ├── management/commands/seed_data.py
│   ├── migrations/         filled when you run makemigrations
│   ├── templates/          HTML templates
│   └── static/couriers/    css/style.css, js/main.js
├── sql/queries.sql         12 SQL queries for DB Browser
└── docs/                   DATABASE_DESIGN.md, ER_Diagram.png
```

## Git & GitHub
```bash
git init
git add .
git commit -m "Initial Django courier management project"
git branch -M main
git remote add origin https://github.com/<your-username>/courier-management.git
git push -u origin main
```
Make small commits as you go (e.g. "Add booking model", "Add tracking page", "Add SQL queries").
Commit the generated `couriers/migrations/0001_initial.py` after running `makemigrations`.

## Deployment (optional)
PythonAnywhere (free) works well: upload/clone the repo, create a virtualenv with Django, set `ALLOWED_HOSTS`, `DEBUG=False`
and a new `SECRET_KEY`, run `migrate` and `collectstatic`, then point the WSGI file at `courier_project.wsgi`.

## Notes
* Times are stored in UTC inside SQLite (Django `USE_TZ=True`) and shown in IST in the app – DB Browser shows UTC.
* Sample data is synthetic.
