from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, username, password=None, **extra_fields):
        if not username:
            raise ValueError('Username is required')
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault('role', 'admin')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(username, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('school_supervisor', 'School Supervisor'),
        ('industry_supervisor', 'Industry Supervisor'),
        ('admin', 'Admin'),
    ]

    username = models.CharField(max_length=100, unique=True)
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    role = models.CharField(max_length=30, choices=ROLE_CHOICES)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = []

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.username

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def is_student(self):
        return self.role == 'student'

    @property
    def is_school_supervisor(self):
        return self.role == 'school_supervisor'

    @property
    def is_industry_supervisor(self):
        return self.role == 'industry_supervisor'

    @property
    def is_admin_user(self):
        return self.role == 'admin'


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    reg_number = models.CharField(max_length=30, unique=True)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    company = models.CharField(max_length=150)
    company_address = models.TextField(blank=True)
    school_supervisor = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='school_students', limit_choices_to={'role': 'school_supervisor'}
    )
    industry_supervisor = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='industry_students', limit_choices_to={'role': 'industry_supervisor'}
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.reg_number})"

    def progress_percent(self):
        if not self.start_date or not self.end_date:
            return 0
        from datetime import date
        today = date.today()
        total = (self.end_date - self.start_date).days
        done = (today - self.start_date).days
        if total <= 0:
            return 0
        return min(100, max(0, int(done / total * 100)))

    def days_left(self):
        if not self.end_date:
            return 0
        from datetime import date
        diff = (self.end_date - date.today()).days
        return max(0, diff)


class SchoolSupervisorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='school_supervisor_profile')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    employee_id = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return self.user.get_full_name()


class IndustrySupervisorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='industry_supervisor_profile')
    company = models.CharField(max_length=150)
    position = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.user.get_full_name()} — {self.company}"


class LogEntry(models.Model):
    TYPE_CHOICES = [('daily', 'Daily'), ('weekly', 'Weekly Summary')]
    STATUS_CHOICES = [('pending', 'Pending'), ('approved', 'Approved'), ('rejected', 'Rejected')]

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='log_entries')
    date = models.DateField(default=timezone.now)
    week_number = models.PositiveIntegerField(default=1)
    entry_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='daily')
    title = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    rating = models.PositiveIntegerField(null=True, blank=True)  # 1–5
    supervisor_feedback = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_logs'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.student} — {self.title} ({self.date})"


class Evidence(models.Model):
    log_entry = models.ForeignKey(LogEntry, on_delete=models.CASCADE, related_name='evidence_files')
    file = models.FileField(upload_to='evidence/%Y/%m/')
    original_name = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def is_image(self):
        ext = self.original_name.rsplit('.', 1)[-1].lower()
        return ext in ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp']

    def file_icon(self):
        ext = self.original_name.rsplit('.', 1)[-1].lower()
        icons = {
            'pdf': '📄', 'doc': '📝', 'docx': '📝',
            'xls': '📊', 'xlsx': '📊', 'csv': '📊',
            'ppt': '📑', 'pptx': '📑',
            'zip': '🗜️', 'rar': '🗜️',
            'mp4': '🎥', 'mov': '🎥',
        }
        return icons.get(ext, '📎')

    def __str__(self):
        return self.original_name


class AttendanceRecord(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField(default=timezone.now)
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)
    confirmed = models.BooleanField(default=False)
    confirmed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='confirmed_attendance'
    )
    confirmed_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ('student', 'date')
        ordering = ['-date']

    def __str__(self):
        return f"{self.student} — {self.date}"


class Feedback(models.Model):
    TYPE_CHOICES = [('school', 'School Supervisor'), ('industry', 'Industry Supervisor')]

    from_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='feedback_given')
    to_student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='feedback_received')
    feedback_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Feedback from {self.from_user} to {self.to_student}"


class VisitSchedule(models.Model):
    STATUS_CHOICES = [('scheduled', 'Scheduled'), ('completed', 'Completed'), ('cancelled', 'Cancelled')]

    scheduled_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='visits_scheduled')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='visits_received')
    visit_date = models.DateField()
    visit_time = models.TimeField()
    purpose = models.CharField(max_length=300)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='scheduled')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['visit_date', 'visit_time']

    def __str__(self):
        return f"Visit: {self.scheduled_by} → {self.student} on {self.visit_date}"
