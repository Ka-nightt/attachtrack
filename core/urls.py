from django.urls import path
from . import views

urlpatterns = [
    # ── Public ──────────────────────────────────────────────────────────────
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/student/', views.register_student, name='register_student'),
    path('register/supervisor/', views.register_supervisor, name='register_supervisor'),
    path('register/admin/', views.register_admin, name='register_admin'),

    # ── Dashboard Router ────────────────────────────────────────────────────
    path('dashboard/', views.dashboard, name='dashboard'),

    # ── Student ─────────────────────────────────────────────────────────────
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/logbook/', views.student_logbook, name='student_logbook'),
    path('student/attendance/', views.student_attendance, name='student_attendance'),
    path('student/feedback/', views.student_feedback, name='student_feedback'),
    path('student/report/', views.student_report, name='student_report'),

    # ── Industry Supervisor ─────────────────────────────────────────────────
    path('industry/dashboard/', views.industry_dashboard, name='industry_dashboard'),
    path('industry/logs/', views.industry_logs, name='industry_logs'),
    path('industry/logs/<int:log_id>/review/', views.review_log, name='review_log'),
    path('industry/attendance/', views.industry_attendance, name='industry_attendance'),
    path('industry/feedback/', views.industry_feedback, name='industry_feedback'),

    # ── School Supervisor ───────────────────────────────────────────────────
    path('school/dashboard/', views.school_dashboard, name='school_dashboard'),
    path('school/students/', views.school_students, name='school_students'),
    path('school/students/<int:student_id>/', views.school_student_detail, name='school_student_detail'),
    path('school/analytics/', views.school_analytics, name='school_analytics'),
    path('school/visits/', views.school_visits, name='school_visits'),
    path('school/feedback/', views.school_feedback, name='school_feedback'),

    # ── Admin ────────────────────────────────────────────────────────────────
    path('admin-panel/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/students/', views.admin_students, name='admin_students'),
    path('admin-panel/students/<int:student_id>/assign/', views.admin_assign, name='admin_assign'),
    path('admin-panel/reports/', views.admin_reports, name='admin_reports'),
    path('admin-panel/supervisors/', views.admin_supervisors, name='admin_supervisors'),
    path('admin-panel/departments/', views.admin_departments, name='admin_departments'),
]
