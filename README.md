# F-HIRE (Campus Placement Management System)

A production-ready Django web application for managing campus recruitment drives, strict placement policy enforcement (`Dream > Core > Mass`), student applications, off-campus tracking, CSV exports, and interactive Chart.js analytics across **Student**, **Placement Department Admin**, and **College Management** roles.

---

## Tech Stack
- **Backend:** Python 3.11+, Django 5.1+ / 6.0
- **Database:** MySQL (via `PyMySQL`) with automatic **SQLite fallback** for local development
- **Frontend:** HTML5, CSS3, Bootstrap 5, Bootstrap Icons, JavaScript, Chart.js 4

---

## Key Features

### 1. Role-Based Access Control (RBAC)
- Custom user model (`placements.User`) with 3 roles:
  1. **Student** (`STUDENT`): Self-registration with academic details & PDF resume upload, profile editing, drive browsing with live eligibility badges, 1-click apply, on-campus application tracker with offer letter downloads, personal off-campus tracker, and placement policy view.
  2. **Placement Department Admin** (`PLACEMENT_ADMIN`): Full Company Drive CRUD, student directory filtering (Course, Branch, Section, Username, Placement Status) with **Export to CSV**, application status updates (`Applied`, `Shortlisted`, `Interviewed`, `Placed`, `Rejected`) + offer letter uploads, automatic recalculation of student offer counts & highest placed category, off-campus records management, and Chart.js analytics dashboard.
  3. **College Management** (`MANAGEMENT`): Read-only oversight across drives, student directory, off-campus placed records, placement policy, and interactive Chart.js analytics dashboard.

### 2. Strict Placement Business Logic (`Dream > Core > Mass`)
Evaluated both in UI status badges and strictly server-side before saving any application:
- **Eligibility Check:** Validates student CGPA (`>= min_cgpa`), active backlogs (`<= max_backlogs`), course, and branch.
- **Maximum 2-Offer Cap:** Students holding 2 on-campus offers are automatically blocked from further on-campus applications.
- **Category Upgrade Rule:**
  - Placed in **Dream** &rarr; cannot apply to **Core** or **Mass**.
  - Placed in **Core** &rarr; cannot apply to **Mass** (may apply to **Core** or **Dream** until the 2-offer cap).
  - Placed in **Mass** &rarr; may apply to **Mass**, **Core**, or **Dream** until the 2-offer cap.
- **Drive Status Badges:** `"Eligible"`, `"Applied"`, `"Ineligible (Criteria)"`, `"Blocked (Placement Policy)"`.

---

## Quick Local Setup (SQLite Default)

```bash
# 1. Navigate to the project folder
cd college_placement_system

# 2. Activate the virtual environment (or create one if setting up fresh)
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS/Linux:
# source venv/bin/activate

# 3. Install dependencies (already installed if using included venv)
pip install -r requirements.txt

# 4. Run database migrations
python manage.py makemigrations
python manage.py migrate

# 5. Create a Django superuser (optional)
python manage.py createsuperuser

# 6. (Optional) Seed demo accounts, drives, and applications
python manage.py seed_placement_data

# 7. Start the development server
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

---

## Switching to MySQL

1. Create a MySQL database:
   ```sql
   CREATE DATABASE college_placement_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
2. Copy `.env.example` to `.env` and update the MySQL settings:
   ```env
   DB_ENGINE=mysql
   MYSQL_DATABASE=college_placement_db
   MYSQL_USER=root
   MYSQL_PASSWORD=your_mysql_password
   MYSQL_HOST=127.0.0.1
   MYSQL_PORT=3306
   ```
3. Run migrations:
   ```bash
   python manage.py migrate
   ```

---

## Creating Placement Admin & College Management Accounts

Students can self-register at `/register/`. To create **Placement Department Admin** or **College Management** accounts:

1. **Via Django Admin (`/django-admin/`):**
   - Run `python manage.py createsuperuser` and log in at `http://127.0.0.1:8000/django-admin/`.
   - Create users and set their **Role** field to `Placement Department Admin` or `College Management`.
2. **Or via `python manage.py shell`:**
   ```python
   from placements.models import User

   admin = User.objects.create_user(
       username="tpo_admin",
       email="tpo@college.edu",
       password="StrongPassword@123",
       role=User.Role.PLACEMENT_ADMIN,
       first_name="TPO",
       last_name="Admin",
   )

   mgmt = User.objects.create_user(
       username="principal",
       email="principal@college.edu",
       password="StrongPassword@123",
       role=User.Role.MANAGEMENT,
       first_name="College",
       last_name="Management",
   )
   ```

### Demo Accounts (if `seed_placement_data` was run)
| Role | Username | Password |
| :--- | :--- | :--- |
| Placement Department Admin | `placement_admin` | `Admin@1234` |
| College Management | `college_dean` | `Dean@1234` |
| Student (2 offers - Max Cap) | `aarav_cse` | `Student@1234` |
| Student (1 Dream offer) | `diya_cse` | `Student@1234` |
| Student (1 Mass offer) | `rohan_it` | `Student@1234` |

---

## Running Tests

```bash
python manage.py test
```

---

## Deploying to the Cloud

The repository includes `Procfile`, `build.sh`, `render.yaml`, `whitenoise`, `gunicorn`, and `dj-database-url` so you can deploy directly.

### Option A: Deploy to Render (Free Blueprint)
1. Push this `college_placement_system` folder to a **GitHub** repository.
2. Sign in to [Render](https://render.com/), click **New + -> Blueprint**, and select your GitHub repo.
3. Render reads `render.yaml` automatically, provisions the PostgreSQL database (`college-placement-db`), runs `./build.sh` (`collectstatic`, `migrate`, `seed_placement_data`), and starts `gunicorn`.
   - Note: On Windows, if `build.sh` needs executable permissions on Linux, run `git update-index --chmod=+x build.sh` before pushing, or set Render's Build Command to `pip install -r requirements.txt && python manage.py collectstatic --no-input && python manage.py migrate --no-input && python manage.py seed_placement_data`.

### Option B: Deploy to PythonAnywhere (Free, Persistent SQLite/MySQL & Uploaded PDFs)
1. Create a free account at [PythonAnywhere](https://www.pythonanywhere.com/) and open a **Bash console**.
2. Clone your GitHub repo and create a virtualenv:
   ```bash
   git clone <your-repo-url> college_placement_system
   cd college_placement_system
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   python manage.py collectstatic --no-input
   python manage.py migrate
   python manage.py seed_placement_data
   ```
3. In the **Web** tab:
   - Add a **Manual configuration** Python web app.
   - Set **Virtualenv** path to `/home/<username>/college_placement_system/venv`.
   - Set **Static files** URL `/static/` -> `/home/<username>/college_placement_system/staticfiles` and `/media/` -> `/home/<username>/college_placement_system/media`.
   - Edit the **WSGI configuration file** to point `sys.path` to `/home/<username>/college_placement_system` and import `placement_portal.wsgi.application`.
   - Set environment variables in WSGI or `.env`: `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=<username>.pythonanywhere.com`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://<username>.pythonanywhere.com`, and a strong `DJANGO_SECRET_KEY`.
   - Click **Reload**.

