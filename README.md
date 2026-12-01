# ServeWise
## Restaurant Management System

ServeWise is a web-based Restaurant Management System developed as an academic project for Total Quality Management (TQM).

The system helps restaurant staff manage daily operations, monitor business activities, maintain records, and improve operational efficiency through a centralized application.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| Flask-SQLAlchemy | Database ORM |
| Flask-Migrate | Database migrations |
| SQLite | Database |
| HTML5 | Frontend structure |
| CSS3 | Frontend styling |
| JavaScript | Frontend interactivity |
| Git & GitHub | Version control |

---

## Main Features and Modules

### 1. Restaurant Operations
- Menu management
- Table management
- Reservation management
- Order management
- Kitchen operations

### 2. Employee Management
- Employee records
- Employee details
- Attendance-related functionality
- Role-based access

### 3. Inventory Management
- Inventory tracking
- Stock monitoring
- Supplier management
- Procurement management
- Stock forecasting

### 4. Financial Management
- Billing management
- Invoice generation
- Payment management
- Expense management

### 5. Total Quality Management
- Audit logging
- Customer feedback management
- Quality-related functionality
- Activity tracking

### 6. Security and Access Control
- User authentication
- Password-based login
- Role-based permissions
- Protected application routes

---

## Project Structure

```text
Restaurant Management System/
│
├── app/
│   ├── models/
│   ├── routes/
│   ├── templates/
│   ├── static/
│   │   ├── css/
│   │   └── js/
│   └── __init__.py
│
├── instance/
│
├── migrations/
│   └── versions/
│
├── tests/
│
├── config.py
├── create_owner.py
├── requirements.txt
├── run.py
├── README.md
└── .gitignore
```

---

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/parthkhatri2522/Restaurant-Management-System.git
```

### 2. Navigate to the project directory

```bash
cd Restaurant-Management-System
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the virtual environment

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 6. Run the application

```bash
python -m flask --app "app:create_app" run --no-debugger --no-reload --host 127.0.0.1 --port 5000
```

Open the application at:

http://127.0.0.1:5000

---

## Running Tests

The project uses pytest for automated testing.

Run the complete test suite:

```bash
python -m pytest -q
```

Run an individual test file:

```bash
python -m pytest tests/test_feedback.py -q
```

---

## Database

The project uses SQLite with Flask-SQLAlchemy for database management.

Flask-Migrate and Alembic are used to manage database schema migrations.

Migration files are maintained in the `migrations/versions/` directory.

---

## User Roles

The application supports the following roles:

1. Restaurant Owner
2. General Manager
3. Assistant / Shift Manager
4. Cashier
5. Accountant
6. HR Manager
7. Head Chef
8. Kitchen Staff
9. Waiter / Server
10. Host / Receptionist
11. Inventory Manager
12. Procurement Manager
13. Quality / Food Safety Officer
14. Housekeeping Supervisor
15. Marketing Manager
16. System Administrator

Access to application features is controlled through role-based permissions.

---

## Version Control

The project is maintained using Git and GitHub.

Repository:

https://github.com/parthkhatri2522/Restaurant-Management-System

---

## Academic Project

**Project Name:** ServeWise – Restaurant Management System

**Subject:** Total Quality Management (TQM)

**Branch:** Computer Science and Engineering

**Specialization:** Artificial Intelligence and Machine Learning

---

## License

This project was developed for academic and educational purposes.