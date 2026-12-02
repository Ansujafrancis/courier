# SwiftCourier – Courier Management System

**Combined DBMS + Full Stack Web Development Project**

**Technologies Used:** Python · Django · SQLite · HTML · CSS · JavaScript · AJAX

<<<<<<< HEAD
---
=======
**Tracking page** (`/track/<tracking number>/`) shows the data of 7 tables: `booking`, `customer_profile`, `branch`,
`service_type`, `booking_add_on`/`add_on`, `payment`
, `tracking_event` (each section is labelled with its table name),
plus a progress bar.
>>>>>>> 37d79e2a7a21d0bb92d39648e57a914e127e0688

## 1. Project Overview

SwiftCourier is a web-based Courier Management System developed using Django and SQLite. It helps customers book and track courier deliveries while allowing administrators to manage bookings, customers, payments, and delivery updates.

The system provides separate functionalities for customers and administrators through role-based access control. It also integrates database management concepts such as relational tables, primary keys, foreign keys, constraints, normalization, SQL queries, and many-to-many relationships.

## 2. Features

The system provides two types of user roles:

### Customer

- Register and log in to the application.
- Book a courier with a live fare estimate using Fetch API/AJAX.
- View only their own courier bookings.
- Open the tracking page to check delivery details and progress.
- Cannot edit or delete bookings.
- Must contact the administrator for booking modifications or cancellations.

### Admin (Staff User)

- Access the administrator dashboard.
- View, edit, and delete all courier bookings.
- View and manage all customer details.
- Create courier bookings on behalf of customers.
- Update courier delivery status using an AJAX-powered dropdown.
- Manage payment information and mark payments as paid.
- Monitor delivery progress and tracking events.

### Security Features

- User registration, login, and logout.
- Role-based access control using the `@admin_required` decorator.
- Server-side permission checking.
- Customers receive HTTP 403 Forbidden when accessing restricted administrator functions.
- Customers can access only their own booking records.
- CSRF tokens on all forms.
- Django ModelForms and field validators for input validation.
- Success and error messages for user actions.

## 3. Courier Tracking System

The tracking page is accessible through:

`/track/<tracking number>/`

It displays information retrieved from seven database tables:

1. `booking` – Main courier booking details.
2. `customer_profile` – Customer information.
3. `branch` – Branch details.
4. `service_type` – Selected courier service.
5. `booking_add_on` / `add_on` – Additional services selected for the booking.
6. `payment` – Payment details and payment status.
7. `tracking_event` – Delivery status history.

Each section is labelled with its corresponding database table name.

The tracking page also contains a visual progress bar to show the current delivery stage.

### Delivery Status Flow

`Booked → Picked up → In transit → Out for delivery → Delivered`

A booking can also be marked as `Cancelled`.

## 4. Database Design

The project uses **SQLite** as its relational database.

It contains eight application tables:

| Table Name | Purpose |
|---|---|
| `branch` | Stores courier branch information. |
| `customer_profile` | Stores customer profile details. |
| `service_type` | Stores available courier service types. |
| `add_on` | Stores additional courier services. |
| `booking` | Stores the main courier booking details. |
| `booking_add_on` | Junction table connecting bookings and add-ons. |
| `payment` | Stores payment information. |
| `tracking_event` | Stores courier tracking and delivery history. |

### Database Concepts Implemented

- Primary Keys (PK)
- Foreign Keys (FK)
- One-to-Many relationships
- Many-to-Many relationships
- UNIQUE constraints
- NOT NULL constraints
- DEFAULT constraints
- CHECK constraints
- Database normalization (1NF, 2NF, and 3NF)

### Database Documentation

The database design documentation and ER diagram are available in the `docs/` folder.

- `docs/DATABASE_DESIGN.md` – Contains the ER diagram explanation, relational schema, constraints, relationships, and normalization details.
- `docs/ER_Diagram.png` – Visual representation of the database relationships.

## 5. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| Django | Web framework and application logic |
| SQLite | Relational database |
| HTML | Webpage structure |
| CSS | Styling and layout |
| JavaScript | Client-side interactivity |
| Fetch API / AJAX | Asynchronous requests without reloading the page |
| Django ORM | Database operations using Python |
| SQL | Direct database queries and operations |
| DB Browser for SQLite | Database inspection and SQL execution |
| Git & GitHub | Version control and project hosting |
| VS Code | Development environment |


## 7. Installation and Setup

### Prerequisites

Make sure the following software is installed:

- Python 3.10 or above
- Visual Studio Code
- Git (optional, for version control)
- DB Browser for SQLite (for SQL operations)

Check the Python version:

```bash
python --version
```

### Step 1: Open the Project

Open the `courier_management` project folder in Visual Studio Code.

Open the terminal using:

**Terminal → New Terminal**

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 3: Activate the Virtual Environment

For Windows:

```bash
venv\Scripts\activate
```

For macOS/Linux:

```bash
source venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Create Database Tables

Generate migrations:

```bash
python manage.py makemigrations
```

Apply migrations:

```bash
python manage.py migrate
```

### Step 6: Insert Sample Data (Optional)

To create demonstration customers, an admin account, and sample bookings:

```bash
python manage.py seed_data
```

### Step 7: Run the Development Server

```bash
python manage.py runserver
```

<<<<<<< HEAD
Open the following URL in your browser:

http://127.0.0.1:8000/
=======
>>>>>>> 37d79e2a7a21d0bb92d39648e57a914e127e0688

The SwiftCourier application is now ready to use.

## 8. Database Operations Using DB Browser for SQLite

The project also demonstrates direct SQL operations using DB Browser for SQLite.

### Steps to Execute SQL Queries

1. First, create a backup of the database file.

   Copy `db.sqlite3` and rename the copy to `db_backup.sqlite3`.

2. Open DB Browser for SQLite.

3. Select **Open Database**.

4. Choose the same `db.sqlite3` file located in the project folder.

5. Navigate to the **Execute SQL** tab.

6. Open `sql/queries.sql` and copy the required SQL queries.

7. Paste the queries into the SQL editor.

8. Execute them using `Ctrl + Enter`.

9. After performing INSERT, UPDATE, or DELETE operations, click `Ctrl + S` (Write Changes).

10. Refresh the web application to view the updated database records.

### Important Notes

- The same SQLite database is shared by Django and DB Browser.
- Bookings created through the web application can be viewed in DB Browser.
- Database changes made through DB Browser can be reflected in the web application after refreshing.
- Use F5 or Refresh in DB Browser to reload database information.
- Do not directly ALTER or DROP Django-managed tables. Make schema changes through Django migrations using `makemigrations` and `migrate`.

The `sql/queries.sql` file contains 12 numbered SQL queries along with constraint and DDL demonstrations.

## 9. Git and GitHub Integration

Git is used for version control, while GitHub is used to store and manage the project repository.

### Initialize Git

```bash
git init
```

### Add Project Files

```bash
git add .
```

### Commit Changes

```bash
git commit -m "Initial Django courier management project"
```

### Set the Main Branch

```bash
git branch -M main
```

### Connect to GitHub

```bash
git remote add origin https://github.com/<Ansujafrancis>/courier.git
```

### Push the Project

```bash
git push -u origin main
```

### Recommended Commit Messages

- Add booking model
- Implement customer registration and login
- Add administrator dashboard
- Implement courier tracking page
- Add AJAX status updates
- Add SQL queries and database documentation

**Important:** Commit the generated migration file `couriers/migrations/0001_initial.py` after running `makemigrations`.

## 10. Additional Notes

1. **Time Zone:** Times are stored in UTC in SQLite because Django uses `USE_TZ=True`. The application displays time in Indian Standard Time (IST). DB Browser displays the stored UTC values.

2. **Sample Data:** All demonstration customer and booking information is synthetic and is used only for testing.

3. **Database Consistency:** Both Django and DB Browser operate on the same SQLite database file.

4. **Security:** Restricted administrator operations are protected using server-side role checks rather than relying only on frontend visibility.

5. **Migrations:** Database schema modifications should be performed through Django migrations.

## 11. Conclusion

SwiftCourier is a full-stack Courier Management System that combines database management concepts with web application development. It provides separate interfaces and permissions for customers and administrators, supports courier booking and tracking, and enables efficient management of delivery status and payments.

The project demonstrates practical implementation of Django, SQLite, HTML, CSS, JavaScript, AJAX, SQL, database relationships, normalization, authentication, authorization, and CRUD operations in a single integrated application.

---

**Project Name:** SwiftCourier – Courier Management System  
**Project Type:** Combined DBMS and Full Stack Web Development Project  
**Backend:** Python Django  
**Database:** SQLite  
**Frontend:** HTML, CSS, JavaScript  
**Database Tool:** DB Browser for SQLite  
**Version Control:** Git and GitHub
