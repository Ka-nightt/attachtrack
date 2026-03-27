@echo off
echo ============================================
echo   AttachTrack — Django Setup Script
echo ============================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Download from https://python.org
    pause
    exit /b 1
)
echo [OK] Python found

:: Create virtual environment
echo.
echo Creating virtual environment...
python -m venv venv
call venv\Scripts\activate.bat

:: Install dependencies
echo.
echo Installing dependencies...
pip install -r requirements.txt

:: Run migrations
echo.
echo Setting up database...
python manage.py makemigrations core
python manage.py migrate

:: Create initial departments
echo.
echo Creating default departments...
python manage.py shell -c "
from core.models import Department
depts = ['Computer Science','Engineering','Business','Nursing','Education','Agriculture','Law','Mathematics']
for d in depts:
    Department.objects.get_or_create(name=d)
print('Departments created:', Department.objects.count())
"

:: Collect static files
echo.
echo Collecting static files...
python manage.py collectstatic --noinput

echo.
echo ============================================
echo   Setup Complete!
echo ============================================
echo.
echo To start the server run:
echo   venv\Scripts\activate
echo   python manage.py runserver
echo.
echo Then open: http://127.0.0.1:8000
echo.
echo Admin registration code: ATTACHTRACK2024
echo ============================================
pause
