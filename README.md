# CollabDocs – Collaborative Document Platform

## 1. Project Overview

CollabDocs is a RESTful backend API built using Django, Django REST Framework, and PostgreSQL. It provides collaborative document management with workspace membership, document version history, threaded comments, tags, and audit logging.

## 2. Technology Stack

- Python 3.12
- Django 6.1.3
- Django REST Framework 3.18.3
- PostgreSQL
- psycopg
- django-environ

## 3. Features

- Custom user management
- Workspace creation and member management
- Role-based workspace membership
- Document CRUD operations
- Automatic document version history
- Threaded comments and replies
- Document tagging
- Audit logs for document creation and updates
- Workspace statistics and document summaries
- Filtering, searching, ordering, and pagination
- Request logging middleware
- Atomic database transactions

## 4. Project Setup

### Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Collabdocs
```

### Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
pip install -r requirements.txt
```

## 5. Environment Configuration

Create a `.env` file in the project root using `.env.example` as a reference.

Configure the following variables:

```env
SECRET_KEY=your-secret-key
DEBUG=True

DB_NAME=colabdocs_db
DB_USER=your-postgresql-username
DB_PASSWORD=your-postgresql-password
DB_HOST=localhost
DB_PORT=5432
```

Use your own local PostgreSQL credentials. Never commit your actual `.env` file.

## 6. Database Setup

Create the PostgreSQL database:

```sql
CREATE DATABASE colabdocs_db;
```

Apply migrations:

```bash
python manage.py migrate
```

Create an administrator:

```bash
python manage.py createsuperuser
```

## 7. Run the Development Server

```bash
python manage.py runserver
```

API root:

http://127.0.0.1:8000/api/

Django administration:

http://127.0.0.1:8000/admin/

## 8. API Endpoints

| Resource | Endpoint |
|---|---|
| Users | `/api/users/` |
| Workspaces | `/api/workspaces/` |
| Workspace Members | `/api/workspace-members/` |
| Documents | `/api/documents/` |
| Document Versions | `/api/document-versions/` |
| Comments | `/api/comments/` |
| Tags | `/api/tags/` |
| Audit Logs | `/api/audit-logs/` |

### Custom endpoints

- `/api/workspaces/{id}/stats/`
- `/api/documents/{id}/summary/`
- `/api/documents/{id}/tags/`
- `/api/documents/{id}/versions/`
- `/api/comments/{id}/replies/`

## 9. Important Implementation Details

- UUID primary keys are used across the application models.
- Workspace creation and owner membership are handled atomically.
- Document creation and version creation are handled atomically.
- Document updates automatically create new versions.
- Document signals generate audit log entries.
- Custom middleware logs HTTP request details.
- Database constraints prevent duplicate workspace memberships.

## 10. Testing

The API endpoints can be tested using Postman.

Import the Postman collection included in the repository and configure the local API base URL:

`http://127.0.0.1:8000`

## 11. Repository Structure

```text
Collabdocs/
│
├── config/
├── core/
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── signals.py
│   ├── middleware.py
│   └── apps.py
│
├── .env.example
├── .gitignore
├── manage.py
├── requirements.txt
├── README.md
└── postman_collection.json
```

## 12. Demo

Demo video: https://drive.google.com/drive/folders/1IQ0KZWPA5LIQbijYHfKkgpOCXsXetuh4?usp=sharing
