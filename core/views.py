from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Avg, Count, Q
from django.http import HttpResponse
from datetime import date
import json

from .models import (
    User, StudentProfile, SchoolSupervisorProfile,
    IndustrySupervisorProfile, LogEntry, Evidence,
    AttendanceRecord, Feedback, VisitSchedule, Department
)
from .forms import (
    StudentRegisterForm, SupervisorRegisterForm, AdminRegisterForm,
    LoginForm, LogEntryForm, ReviewLogForm, FeedbackForm,
    VisitScheduleForm, AssignSupervisorsForm, DepartmentForm
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def role_required(*roles):
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            if request.user.role not in roles:
                messages.error(request, "You do not have permission to access that page.")
                return redirect('dashboard')
            return view_func(request, *args, **kwargs)
        wrapper.__name__ = view_func.__name__
        return wrapper
    return decorator


# ── Auth Views ────────────────────────────────────────────────────────────────

def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    features = [
        ('📖', 'Digital Logbooks', 'Daily & weekly entries'),
        ('📎', 'File Evidence', 'Upload photos & docs'),
        ('✅', 'Attendance', 'Check-in & verification'),
        ('💬', 'Feedback', 'Real-time supervisor comments'),
        ('📊', 'Analytics', 'Progress monitoring'),
        ('📅', 'Visit Scheduling', 'Plan physical visits'),
    ]
    return render(request, 'core/home.html', {'features': features})


def register_student(request):
    form = StudentRegisterForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            cd = form.cleaned_data

            # Get reg number — clean_reg_number returns a plain string
            rn = cd['reg_number']
            if isinstance(rn, str):
                rn = rn.upper().strip()

            # Get department — clean_department returns a Department object or None
            dept = cd.get('department')

            try:
                user = User.objects.create_user(
                    username=rn,
                    password=cd['password'],
                    first_name=cd['first_name'].strip(),
                    last_name=cd['last_name'].strip(),
                    role='student',
                )
                StudentProfile.objects.create(
                    user=user,
                    reg_number=rn,
                    department=dept if hasattr(dept, 'pk') else None,
                    company=cd['company'].strip(),
                    company_address=cd.get('company_address', '').strip(),
                    start_date=cd['start_date'],
                    end_date=cd['end_date'],
                )
                login(request, user)
                messages.success(request, f"Welcome {user.first_name}! Your account has been created.")
                return redirect('dashboard')

            except Exception as e:
                messages.error(request, f"Registration failed: {str(e)}")
        else:
            # Form is invalid — errors will show in template
            pass

    departments = Department.objects.all().order_by('name')
    return render(request, 'core/register_student.html', {'form': form, 'departments': departments})
def register_supervisor(request):
    form = SupervisorRegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        cd = form.cleaned_data
        role = cd['role']
        username = f"{cd['first_name'].lower().replace(' ', '_')}_{cd['last_name'].lower()}_{User.objects.count()}"
        user = User.objects.create_user(
            username=username,
            password=cd['password'],
            first_name=cd['first_name'],
            last_name=cd['last_name'],
            email=cd.get('email', ''),
            role=role,
        )
        if role == 'school_supervisor':
            SchoolSupervisorProfile.objects.create(
                user=user,
                department=cd.get('department'),
                employee_id=cd.get('employee_id', ''),
            )
        else:
            IndustrySupervisorProfile.objects.create(
                user=user,
                company=cd['company'],
                position=cd.get('position', ''),
            )
        login(request, user)
        messages.success(request, f"Welcome {user.first_name}! Your supervisor account has been created.")
        return redirect('dashboard')
    departments = Department.objects.all().order_by('name')
    return render(request, 'core/register_supervisor.html', {'form': form, 'departments': departments})

def register_admin(request):
    form = AdminRegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        cd = form.cleaned_data
        username = f"admin_{cd['first_name'].lower()}_{cd['last_name'].lower()}_{User.objects.count()}"
        user = User.objects.create_user(
            username=username,
            password=cd['password'],
            first_name=cd['first_name'],
            last_name=cd['last_name'],
            email=cd.get('email', ''),
            role='admin',
            is_staff=True,
        )
        login(request, user)
        messages.success(request, f"Welcome {user.first_name}! Admin account created.")
        return redirect('dashboard')
    return render(request, 'core/register_admin.html', {'form': form})

 
def login_view(request):
    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        cd = form.cleaned_data
        role = cd['role']
        identifier = cd['identifier'].strip()
        password = cd['password']
        user = None

        if role == 'student':
            # Try every possible way a student account could exist
            identifier_upper = identifier.upper()
            
            # Method 1: match via StudentProfile reg_number (most reliable)
            try:
                profile = StudentProfile.objects.get(reg_number__iexact=identifier_upper)
                if profile.user.check_password(password):
                    user = profile.user
            except StudentProfile.DoesNotExist:
                pass

            # Method 2: fallback — match by username directly
            if not user:
                try:
                    candidate = User.objects.get(
                        role='student',
                        username__iexact=identifier_upper
                    )
                    if candidate.check_password(password):
                        user = candidate
                except User.DoesNotExist:
                    pass

            # Method 3: last resort — loop all students and compare
            if not user:
                for candidate in User.objects.filter(role='student'):
                    if candidate.check_password(password):
                        try:
                            p = candidate.student_profile
                            if p.reg_number.upper() == identifier_upper:
                                user = candidate
                                break
                        except Exception:
                            pass

        else:
            candidates = User.objects.filter(role=role)
            for candidate in candidates:
                full_name = f"{candidate.first_name} {candidate.last_name}".strip()
                if full_name.lower() == identifier.lower() and candidate.check_password(password):
                    user = candidate
                    break

        if user:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid credentials. Please check your details and try again.")

    return render(request, 'core/login.html', {'form': form})
def logout_view(request):
    logout(request)
    return redirect('login')


# ── Dashboard Router ──────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    role = request.user.role
    if role == 'student':
        return redirect('student_dashboard')
    elif role == 'school_supervisor':
        return redirect('school_dashboard')
    elif role == 'industry_supervisor':
        return redirect('industry_dashboard')
    elif role == 'admin':
        return redirect('admin_dashboard')
    return redirect('login')


# ── Student Views ─────────────────────────────────────────────────────────────

@login_required
@role_required('student')
def student_dashboard(request):
    user = request.user
    profile = get_object_or_404(StudentProfile, user=user)
    logs = LogEntry.objects.filter(student=user)
    attendance = AttendanceRecord.objects.filter(student=user)
    feedback = Feedback.objects.filter(to_student=user)
    visits = VisitSchedule.objects.filter(student=user, status='scheduled')
    today_att = attendance.filter(date=date.today()).first()

    context = {
        'profile': profile,
        'total_logs': logs.count(),
        'approved_logs': logs.filter(status='approved').count(),
        'pending_logs': logs.filter(status='pending').count(),
        'confirmed_days': attendance.filter(confirmed=True).count(),
        'total_days': attendance.count(),
        'recent_logs': logs[:4],
        'upcoming_visits': visits[:3],
        'unread_feedback': feedback.count(),
        'progress': profile.progress_percent(),
        'days_left': profile.days_left(),
        'today_att': today_att,
    }
    return render(request, 'core/student/dashboard.html', context)


@login_required
@role_required('student')
def student_logbook(request):
    user = request.user
    profile = get_object_or_404(StudentProfile, user=user)
    logs = LogEntry.objects.filter(student=user).prefetch_related('evidence_files')
    status_filter = request.GET.get('status', 'all')
    if status_filter != 'all':
        logs = logs.filter(status=status_filter)

    form = LogEntryForm()
    if request.method == 'POST':
        form = LogEntryForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.student = user
            entry.save()
            files = request.FILES.getlist('evidence_files')
            for f in files:
                Evidence.objects.create(
                    log_entry=entry,
                    file=f,
                    original_name=f.name
                )
            messages.success(request, "Log entry submitted successfully.")
            return redirect('student_logbook')

    context = {
        'logs': logs,
        'form': form,
        'status_filter': status_filter,
        'profile': profile,
    }
    return render(request, 'core/student/logbook.html', context)


@login_required
@role_required('student')
def student_attendance(request):
    user = request.user
    attendance = AttendanceRecord.objects.filter(student=user)
    today = date.today()
    today_att = attendance.filter(date=today).first()

    if request.method == 'POST':
        action = request.POST.get('action')
        now = timezone.now().time()
        if action == 'checkin' and not today_att:
            AttendanceRecord.objects.create(student=user, date=today, check_in=now)
            messages.success(request, f"Checked in at {now.strftime('%H:%M')}.")
        elif action == 'checkout' and today_att and not today_att.check_out:
            today_att.check_out = now
            today_att.save()
            messages.success(request, f"Checked out at {now.strftime('%H:%M')}.")
        return redirect('student_attendance')

    confirmed = attendance.filter(confirmed=True).count()
    context = {
        'attendance': attendance,
        'today_att': attendance.filter(date=today).first(),
        'total_days': attendance.count(),
        'confirmed_days': confirmed,
        'pending_days': attendance.count() - confirmed,
    }
    return render(request, 'core/student/attendance.html', context)


@login_required
@role_required('student')
def student_feedback(request):
    feedback = Feedback.objects.filter(to_student=request.user)
    return render(request, 'core/student/feedback.html', {'feedback': feedback})


@login_required
@role_required('student')
def student_report(request):
    user = request.user
    profile = get_object_or_404(StudentProfile, user=user)
    logs = LogEntry.objects.filter(student=user).prefetch_related('evidence_files')
    attendance = AttendanceRecord.objects.filter(student=user)
    feedback = Feedback.objects.filter(to_student=user)
    approved = logs.filter(status='approved')
    avg_rating = approved.filter(rating__isnull=False).aggregate(avg=Avg('rating'))['avg']

    context = {
        'profile': profile,
        'logs': logs,
        'approved_logs': approved.count(),
        'pending_logs': logs.filter(status='pending').count(),
        'total_logs': logs.count(),
        'attendance': attendance,
        'confirmed_days': attendance.filter(confirmed=True).count(),
        'total_days': attendance.count(),
        'feedback': feedback,
        'avg_rating': round(avg_rating, 1) if avg_rating else None,
        'progress': profile.progress_percent(),
        'days_left': profile.days_left(),
    }
    return render(request, 'core/student/report.html', context)


# ── Industry Supervisor Views ─────────────────────────────────────────────────

@login_required
@role_required('industry_supervisor')
def industry_dashboard(request):
    user = request.user
    students = User.objects.filter(
        role='student', student_profile__industry_supervisor=user
    ).select_related('student_profile')
    logs = LogEntry.objects.filter(student__in=students)
    attendance = AttendanceRecord.objects.filter(student__in=students)

    context = {
        'students': students,
        'total_logs': logs.count(),
        'pending_logs': logs.filter(status='pending').count(),
        'approved_logs': logs.filter(status='approved').count(),
        'pending_attendance': attendance.filter(confirmed=False).count(),
    }
    return render(request, 'core/industry/dashboard.html', context)


@login_required
@role_required('industry_supervisor')
def industry_logs(request):
    user = request.user
    students = User.objects.filter(role='student', student_profile__industry_supervisor=user)
    logs = LogEntry.objects.filter(student__in=students).prefetch_related('evidence_files').select_related('student')
    student_filter = request.GET.get('student', 'all')
    if student_filter != 'all':
        logs = logs.filter(student__id=student_filter)

    context = {
        'logs': logs,
        'students': students,
        'student_filter': student_filter,
    }
    return render(request, 'core/industry/logs.html', context)


@login_required
@role_required('industry_supervisor')
def review_log(request, log_id):
    user = request.user
    students = User.objects.filter(role='student', student_profile__industry_supervisor=user)
    log = get_object_or_404(LogEntry, id=log_id, student__in=students)

    form = ReviewLogForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        cd = form.cleaned_data
        log.status = cd['status']
        log.rating = cd.get('rating')
        log.supervisor_feedback = cd.get('supervisor_feedback', '')
        log.reviewed_by = user
        log.reviewed_at = timezone.now()
        log.save()
        messages.success(request, f"Log entry {cd['status']}.")
        return redirect('industry_logs')

    return render(request, 'core/industry/review_log.html', {'log': log, 'form': form})


@login_required
@role_required('industry_supervisor')
def industry_attendance(request):
    user = request.user
    students = User.objects.filter(role='student', student_profile__industry_supervisor=user)
    attendance = AttendanceRecord.objects.filter(student__in=students).select_related('student')

    if request.method == 'POST':
        att_id = request.POST.get('att_id')
        att = get_object_or_404(AttendanceRecord, id=att_id, student__in=students)
        att.confirmed = True
        att.confirmed_by = user
        att.confirmed_at = timezone.now()
        att.save()
        messages.success(request, "Attendance confirmed.")
        return redirect('industry_attendance')

    context = {
        'attendance': attendance,
        'students': students,
    }
    return render(request, 'core/industry/attendance.html', context)


@login_required
@role_required('industry_supervisor')
def industry_feedback(request):
    user = request.user
    students = User.objects.filter(role='student', student_profile__industry_supervisor=user)
    my_feedback = Feedback.objects.filter(from_user=user)

    if request.method == 'POST':
        student_id = request.POST.get('student_id')
        student = get_object_or_404(User, id=student_id, id__in=students.values_list('id', flat=True))
        form = FeedbackForm(request.POST)
        if form.is_valid():
            fb = form.save(commit=False)
            fb.from_user = user
            fb.to_student = student
            fb.feedback_type = 'industry'
            fb.save()
            messages.success(request, "Feedback sent.")
            return redirect('industry_feedback')
    else:
        form = FeedbackForm()

    context = {'students': students, 'my_feedback': my_feedback, 'form': form}
    return render(request, 'core/industry/feedback.html', context)


# ── School Supervisor Views ───────────────────────────────────────────────────

@login_required
@role_required('school_supervisor')
def school_dashboard(request):
    user = request.user
    students = User.objects.filter(
        role='student', student_profile__school_supervisor=user
    ).select_related('student_profile')
    logs = LogEntry.objects.filter(student__in=students)
    visits = VisitSchedule.objects.filter(scheduled_by=user, status='scheduled')

    context = {
        'students': students,
        'total_logs': logs.count(),
        'approved_logs': logs.filter(status='approved').count(),
        'scheduled_visits': visits.count(),
        'student_count': students.count(),
    }
    return render(request, 'core/school/dashboard.html', context)


@login_required
@role_required('school_supervisor')
def school_students(request):
    user = request.user
    students = User.objects.filter(
        role='student', student_profile__school_supervisor=user
    ).select_related('student_profile')
    context = {'students': students}
    return render(request, 'core/school/students.html', context)


@login_required
@role_required('school_supervisor')
def school_student_detail(request, student_id):
    user = request.user
    student = get_object_or_404(
        User, id=student_id, role='student',
        student_profile__school_supervisor=user
    )
    profile = student.student_profile
    logs = LogEntry.objects.filter(student=student).prefetch_related('evidence_files')
    attendance = AttendanceRecord.objects.filter(student=student)
    feedback = Feedback.objects.filter(to_student=student)
    avg_rating = logs.filter(rating__isnull=False).aggregate(avg=Avg('rating'))['avg']

    context = {
        'student': student,
        'profile': profile,
        'logs': logs,
        'attendance': attendance,
        'feedback': feedback,
        'avg_rating': round(avg_rating, 1) if avg_rating else None,
        'progress': profile.progress_percent(),
        'approved_logs': logs.filter(status='approved').count(),
        'confirmed_days': attendance.filter(confirmed=True).count(),
    }
    return render(request, 'core/school/student_detail.html', context)


@login_required
@role_required('school_supervisor')
def school_analytics(request):
    user = request.user
    students = User.objects.filter(
        role='student', student_profile__school_supervisor=user
    ).select_related('student_profile')
    logs = LogEntry.objects.filter(student__in=students)
    attendance = AttendanceRecord.objects.filter(student__in=students)

    approval_rate = 0
    if logs.count() > 0:
        approval_rate = round(logs.filter(status='approved').count() / logs.count() * 100)

    avg_logs = round(logs.count() / students.count(), 1) if students.count() > 0 else 0
    att_confirm_rate = 0
    if attendance.count() > 0:
        att_confirm_rate = round(attendance.filter(confirmed=True).count() / attendance.count() * 100)

    student_stats = []
    for s in students:
        s_logs = logs.filter(student=s)
        s_att = attendance.filter(student=s)
        avg_r = s_logs.filter(rating__isnull=False).aggregate(avg=Avg('rating'))['avg']
        student_stats.append({
            'student': s,
            'profile': s.student_profile,
            'log_count': s_logs.count(),
            'approved': s_logs.filter(status='approved').count(),
            'pending': s_logs.filter(status='pending').count(),
            'avg_rating': round(avg_r, 1) if avg_r else None,
            'att_days': s_att.count(),
            'confirmed': s_att.filter(confirmed=True).count(),
            'progress': s.student_profile.progress_percent(),
        })

    context = {
        'approval_rate': approval_rate,
        'avg_logs': avg_logs,
        'att_confirm_rate': att_confirm_rate,
        'student_stats': student_stats,
        'total_logs': logs.count(),
        'pending_logs': logs.filter(status="pending").count(),
        'approved_logs': logs.filter(status="approved").count(),
        'rejected_logs': logs.filter(status="rejected").count(),
        'status_dist': [
            ("Approved", logs.filter(status="approved").count(), "#22c55e"),
            ("Pending",  logs.filter(status="pending").count(),  "#f59e0b"),
            ("Rejected", logs.filter(status="rejected").count(), "#ef4444"),
        ],
    }
    return render(request, 'core/school/analytics.html', context)


@login_required
@role_required('school_supervisor')
def school_visits(request):
    user = request.user
    students = User.objects.filter(role='student', student_profile__school_supervisor=user)
    visits = VisitSchedule.objects.filter(scheduled_by=user).select_related('student')

    if request.method == 'POST':
        form = VisitScheduleForm(supervisor=user, data=request.POST)
        if form.is_valid():
            visit = form.save(commit=False)
            visit.scheduled_by = user
            visit.save()
            messages.success(request, "Visit scheduled successfully.")
            return redirect('school_visits')
    else:
        form = VisitScheduleForm(supervisor=user)

    if request.POST.get('complete_visit'):
        visit = get_object_or_404(VisitSchedule, id=request.POST.get('complete_visit'), scheduled_by=user)
        visit.status = 'completed'
        visit.save()
        return redirect('school_visits')

    context = {'visits': visits, 'form': form, 'students': students}
    return render(request, 'core/school/visits.html', context)


@login_required
@role_required('school_supervisor')
def school_feedback(request):
    user = request.user
    students = User.objects.filter(role='student', student_profile__school_supervisor=user)
    my_feedback = Feedback.objects.filter(from_user=user)

    if request.method == 'POST':
        student_id = request.POST.get('student_id')
        student = get_object_or_404(User, id=student_id, id__in=students.values_list('id', flat=True))
        form = FeedbackForm(request.POST)
        if form.is_valid():
            fb = form.save(commit=False)
            fb.from_user = user
            fb.to_student = student
            fb.feedback_type = 'school'
            fb.save()
            messages.success(request, "Feedback sent.")
            return redirect('school_feedback')
    else:
        form = FeedbackForm()

    context = {'students': students, 'my_feedback': my_feedback, 'form': form}
    return render(request, 'core/school/feedback.html', context)


# ── Admin Views ───────────────────────────────────────────────────────────────

@login_required
@role_required('admin')
def admin_dashboard(request):
    students = User.objects.filter(role='student').select_related('student_profile')
    school_sups = User.objects.filter(role='school_supervisor')
    industry_sups = User.objects.filter(role='industry_supervisor')
    logs = LogEntry.objects.all()
    attendance = AttendanceRecord.objects.all()

    unassigned = students.filter(
        Q(student_profile__school_supervisor__isnull=True) |
        Q(student_profile__industry_supervisor__isnull=True)
    ).count()

    context = {
        'total_students': students.count(),
        'total_school_sups': school_sups.count(),
        'total_industry_sups': industry_sups.count(),
        'total_logs': logs.count(),
        'unassigned_students': unassigned,
        'recent_students': students.order_by('-id')[:5],
        'approved_logs': logs.filter(status='approved').count(),
        'pending_logs': logs.filter(status='pending').count(),
    }
    return render(request, 'core/admin/dashboard.html', context)


@login_required
@role_required('admin')
def admin_students(request):
    students = User.objects.filter(role='student').select_related(
        'student_profile', 'student_profile__department',
        'student_profile__school_supervisor', 'student_profile__industry_supervisor'
    )
    dept_filter = request.GET.get('dept', 'all')
    departments = Department.objects.all()
    if dept_filter != 'all':
        students = students.filter(student_profile__department__name=dept_filter)

    context = {
        'students': students,
        'departments': departments,
        'dept_filter': dept_filter,
    }
    return render(request, 'core/admin/students.html', context)


@login_required
@role_required('admin')
def admin_assign(request, student_id):
    student = get_object_or_404(User, id=student_id, role='student')
    profile = student.student_profile
    initial = {
        'school_supervisor': profile.school_supervisor,
        'industry_supervisor': profile.industry_supervisor,
    }
    form = AssignSupervisorsForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        profile.school_supervisor = form.cleaned_data['school_supervisor']
        profile.industry_supervisor = form.cleaned_data['industry_supervisor']
        profile.save()
        messages.success(request, f"Supervisors assigned to {student.get_full_name()}.")
        return redirect('admin_students')

    context = {'student': student, 'profile': profile, 'form': form}
    return render(request, 'core/admin/assign.html', context)


@login_required
@role_required('admin')
def admin_reports(request):
    departments = Department.objects.annotate(
        student_count=Count('studentprofile', distinct=True)
    )
    dept_stats = []
    for dept in Department.objects.all():
        students = User.objects.filter(role='student', student_profile__department=dept)
        logs = LogEntry.objects.filter(student__in=students)
        attendance = AttendanceRecord.objects.filter(student__in=students)
        avg_p = 0
        if students.exists():
            avg_p = round(sum(s.student_profile.progress_percent() for s in students) / students.count())
        dept_stats.append({
            'dept': dept,
            'student_count': students.count(),
            'log_count': logs.count(),
            'approved': logs.filter(status='approved').count(),
            'att_days': attendance.count(),
            'avg_progress': avg_p,
        })

    all_students = User.objects.filter(role='student').select_related('student_profile')
    context = {
        'dept_stats': dept_stats,
        'all_students': all_students,
        'total_logs': LogEntry.objects.count(),
        'total_approved': LogEntry.objects.filter(status='approved').count(),
    }
    return render(request, 'core/admin/reports.html', context)


@login_required
@role_required('admin')
def admin_supervisors(request):
    school_sups = User.objects.filter(role='school_supervisor').select_related('school_supervisor_profile')
    industry_sups = User.objects.filter(role='industry_supervisor').select_related('industry_supervisor_profile')
    context = {
        'school_sups': school_sups,
        'industry_sups': industry_sups,
    }
    return render(request, 'core/admin/supervisors.html', context)


@login_required
@role_required('admin')
def admin_departments(request):
    form = DepartmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Department added.")
        return redirect('admin_departments')
    departments = Department.objects.annotate(student_count=Count('studentprofile'))
    return render(request, 'core/admin/departments.html', {'form': form, 'departments': departments})
