# MaintaTex - Machine Maintenance Management System

A Django web application for managing machine breakdowns, interventions, and maintenance schedules using MongoDB for business data.

## Tech Stack

- **Django 6.1** - Web framework
- **MongoDB** - Database for business data (Machines, Breakdowns, Interventions)
- **MongoEngine** - Python ORM for MongoDB
- **SQLite** - For Django auth, sessions, and admin (User, Group)

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file in the project root:

```env
MONGO_URI=mongodb://localhost:27017/maintatex
MONGO_DB=maintatex
```

### 3. Start MongoDB

Make sure MongoDB is running on `localhost:27017`.

### 4. Run Migrations (for auth/admin only)

```bash
python manage.py migrate
```

### 5. Seed Sample Data (Optional)

If MongoDB is empty, run:

```bash
python seed_data.py
```

### 6. Run Server

```bash
python manage.py runserver
```

## Default Login Credentials

| Username | Password | Role |
|----------|----------|------|
| anwer | yuri95056941 | Superuser |
| admin | admin123 | Administrator |
| prod_mgr | admin123 | Production Manager |
| maint_mgr | admin123 | Maintenance Manager |
| tech1 | admin123 | Technician |
| tech2 | admin123 | Technician |

## Roles and Permissions

| Role | Manage users | Manage machines | Report breakdowns | Assign interventions | Perform repairs |
|---|---:|---:|---:|---:|---:|
| Superuser (`anwer`) | Yes | Yes | Yes | Yes | Yes |
| Administrator (`admin`) | Yes | Yes | Yes | Yes | No |
| Maintenance Manager | No | View | View | Yes | No |
| Production Manager | No | View | Yes | No | No |
| Technician | No | View | No | No | Yes |

The Django superuser uses Jazzmin at `/admin/`. Application roles use the
MaintaTex pages and keep business data in MongoDB.

## Project Structure

```
MaintaTex/
├── core/                 # Main app
│   ├── models.py        # MongoEngine Documents (Machine, Breakdown, Intervention, Profile)
│   ├── views.py         # Class-Based Views (CBV)
│   ├── forms.py         # Django Forms
│   ├── urls.py          # URL routing
│   └── templates/       # HTML templates
├── MaintaTex/           # Project settings
│   ├── settings.py      # MongoDB connection configured
│   └── urls.py
├── seed_data.py         # Sample data seeding script
├── manage.py
└── requirements.txt
```

## MongoDB Collections

- `machines` - Machine inventory
- `breakdowns` - Machine breakdown reports
- `interventions` - Maintenance interventions
- `profiles` - User roles and profiles

## Admin Interface

- Access: `http://localhost:8000/admin/`
- Manages: Users, Groups (Django auth)
- `anwer` is the only Django superuser
- Note: MongoEngine documents are managed through web pages, not Django admin

## Key Concepts

1. **Class-Based Views (CBV)** - All views are classes, not functions
2. **MongoEngine** - Business data stored in MongoDB, not Django ORM
3. **Separation** - SQLite for auth, MongoDB for business data