# AttachTrack — Smart Internship & Attachment Monitoring System

A full Django web application for monitoring student internships and attachments.

---

## Requirements

- Python 3.10 or newer — https://python.org
- Windows, Mac, or Linux

---

## Quick Setup (Windows)

1. Download and unzip the project folder
2. Double-click **setup.bat** — it will install everything automatically
3. After it finishes, run:
   ```
   venv\Scripts\activate
   python manage.py runserver
   ```
4. Open your browser at **http://127.0.0.1:8000**

---

## Manual Setup (Mac / Linux)

```bash
# 1. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run migrations
python manage.py makemigrations core
python manage.py migrate

# 4. Create default departments
python manage.py shell -c "
from core.models import Department
for d in ['Computer Science','Engineering','Business','Nursing','Education','Agriculture']:
    Department.objects.get_or_create(name=d)
"

# 5. Start the server
python manage.py runserver
```

Open **http://127.0.0.1:8000**

---

## User Roles & How to Register

### Students
- Go to /register/student/
- Fill in your registration number (e.g. COM/0002/22), name, department, company, dates, and password
- Log in using your **Registration Number** and password

### Supervisors (School & Industry)
- Go to /register/supervisor/
- Choose your role (School Supervisor or Industry Supervisor)
- Fill in your name (include title e.g. "Dr." in First Name), department or company, and password
- Log in using your **Full Name** (e.g. "Dr. James Kariuki") and password

### Admin
- Go to /register/admin/
- Enter your name, password, and the admin registration code: **ATTACHTRACK2024**
- Log in using your **Full Name** and password
- Change the admin code in `core/forms.py` before going live

---

## Features by Role

| Feature | Student | Industry Sup. | School Sup. | Admin |
|---|---|---|---|---|
| Register & Login | ✅ | ✅ | ✅ | ✅ |
| Digital Logbook | ✅ | | | |
| Upload Evidence (photos/docs) | ✅ | | | |
| Mark Attendance | ✅ | | | |
| View Feedback | ✅ | | | |
| Generate Report | ✅ | | | |
| Approve/Reject Logs | | ✅ | | |
| Rate Performance (1–5) | | ✅ | | |
| Confirm Attendance | | ✅ | | |
| Give Feedback | | ✅ | ✅ | |
| Monitor Progress Remotely | | | ✅ | |
| Analytics Dashboard | | | ✅ | |
| Schedule Physical Visits | | | ✅ | |
| Assign Supervisors | | | | ✅ |
| Department Reports | | | | ✅ |
| Manage Departments | | | | ✅ |

---

## File Structure

```
attachtrack/
├── manage.py
├── requirements.txt
├── setup.bat              ← Windows quick setup
├── attachtrack/
│   ├── settings.py
│   └── urls.py
└── core/
    ├── models.py          ← All database models
    ├── views.py           ← All page logic
    ├── forms.py           ← All forms
    ├── urls.py            ← URL routing
    └── templates/core/
        ├── base.html      ← Shared layout & CSS
        ├── home.html
        ├── login.html
        ├── register_*.html
        ├── student/       ← Student pages
        ├── industry/      ← Industry supervisor pages
        ├── school/        ← School supervisor pages
        └── admin/         ← Admin pages
```

---

## Changing the Admin Code

Open `core/forms.py` and find:
```python
if code != 'ATTACHTRACK2024':
```
Change `ATTACHTRACK2024` to your own secret code.

---

## Media Files

Uploaded evidence files are saved in the `media/` folder.
In production, configure a proper cloud storage like AWS S3.
