from django import forms
from django.contrib.auth import authenticate
from .models import (
    User, StudentProfile, SchoolSupervisorProfile,
    IndustrySupervisorProfile, LogEntry, Evidence,
    AttendanceRecord, Feedback, VisitSchedule, Department
)


# ── Auth Forms ────────────────────────────────────────────────────────────────

class StudentRegisterForm(forms.Form):
    reg_number = forms.CharField(
        max_length=30, label="Registration Number",
        widget=forms.TextInput(attrs={'placeholder': 'e.g. COM/0002/22'})
    )
    first_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'placeholder': 'First name'}))
    last_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'placeholder': 'Last name'}))
    department = forms.CharField(
        max_length=100, required=False,
        label="Department",
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Computer Science',
            'list': 'department-list',
            'autocomplete': 'off',
        })
    )
    company = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'placeholder': 'Attachment company'}))
    company_address = forms.CharField(required=False, widget=forms.TextInput(attrs={'placeholder': 'Company address (optional)'}))
    start_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Create password'}))
    password2 = forms.CharField(label="Confirm Password", widget=forms.PasswordInput(attrs={'placeholder': 'Repeat password'}))

    def clean_reg_number(self):
        rn = self.cleaned_data['reg_number'].upper()
        if StudentProfile.objects.filter(reg_number=rn).exists():
            raise forms.ValidationError("This registration number is already registered.")
        return rn

    def clean_department(self):
        name = self.cleaned_data.get('department', '').strip()
        if isinstance(name, str):
            name = name.strip()
        if name:
            dept, _ = Department.objects.get_or_create(name=name)
            return dept
        return None

    def clean(self):
        cd = super().clean()
        if cd.get('password') != cd.get('password2'):
            raise forms.ValidationError("Passwords do not match.")
        return cd


class SupervisorRegisterForm(forms.Form):
    ROLE_CHOICES = [
        ('school_supervisor', 'School Supervisor'),
        ('industry_supervisor', 'Industry Supervisor'),
    ]
    role = forms.ChoiceField(choices=ROLE_CHOICES)
    first_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'placeholder': 'First name (e.g. Dr. James)'}))
    last_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'placeholder': 'Last name'}))
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={'placeholder': 'Email (optional)'}))
    department = forms.CharField(
        max_length=100, required=False,
        label="Department (School Supervisors)",
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Computer Science',
            'list': 'department-list',
            'autocomplete': 'off',
        })
    )
    company = forms.CharField(
        max_length=150, required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Company (Industry Supervisors)'}),
        label="Company (Industry Supervisors)"
    )
    position = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'placeholder': 'Job title/position'}))
    employee_id = forms.CharField(max_length=50, required=False, widget=forms.TextInput(attrs={'placeholder': 'Employee/Staff ID (optional)'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Create password'}))
    password2 = forms.CharField(label="Confirm Password", widget=forms.PasswordInput(attrs={'placeholder': 'Repeat password'}))

    def clean_department(self):
        name = self.cleaned_data.get('department', '').strip()
        if name:
            dept, _ = Department.objects.get_or_create(name=name)
            return dept
        return None

    def clean(self):
        cd = super().clean()
        if cd.get('password') != cd.get('password2'):
            raise forms.ValidationError("Passwords do not match.")
        role = cd.get('role')
        if role == 'school_supervisor' and not cd.get('department'):
            raise forms.ValidationError("Department is required for school supervisors.")
        if role == 'industry_supervisor' and not cd.get('company'):
            raise forms.ValidationError("Company is required for industry supervisors.")
        return cd


class AdminRegisterForm(forms.Form):
    first_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'placeholder': 'First name'}))
    last_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'placeholder': 'Last name'}))
    email = forms.EmailField(required=False)
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Create password'}))
    password2 = forms.CharField(label="Confirm Password", widget=forms.PasswordInput(attrs={'placeholder': 'Repeat password'}))
    admin_code = forms.CharField(
        max_length=50, label="Admin Registration Code",
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter admin code'}),
        help_text="Required to create an admin account"
    )

    def clean_admin_code(self):
        code = self.cleaned_data.get('admin_code')
        if code != 'ATTACHTRACK2026':
            raise forms.ValidationError("Invalid admin registration code.")
        return code

    def clean(self):
        cd = super().clean()
        if cd.get('password') != cd.get('password2'):
            raise forms.ValidationError("Passwords do not match.")
        return cd


class LoginForm(forms.Form):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('school_supervisor', 'School Supervisor'),
        ('industry_supervisor', 'Industry Supervisor'),
        ('admin', 'Admin'),
    ]
    role = forms.ChoiceField(choices=ROLE_CHOICES)
    identifier = forms.CharField(
        max_length=200, label="Registration Number / Full Name",
        widget=forms.TextInput(attrs={'placeholder': 'Reg. No. or First Last name'})
    )
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Password'}))


# ── Student Forms ─────────────────────────────────────────────────────────────

class LogEntryForm(forms.ModelForm):
    class Meta:
        model = LogEntry
        fields = ['title', 'description', 'entry_type', 'week_number', 'date']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Activity title'}),
            'description': forms.Textarea(attrs={'rows': 5, 'placeholder': 'Describe your work in detail...'}),
            'date': forms.DateInput(attrs={'type': 'date'}),
        }


class AttendanceForm(forms.Form):
    action = forms.ChoiceField(choices=[('checkin', 'Check In'), ('checkout', 'Check Out')])


# ── Supervisor Forms ──────────────────────────────────────────────────────────

class ReviewLogForm(forms.Form):
    STATUS_CHOICES = [('approved', 'Approve'), ('rejected', 'Reject')]
    status = forms.ChoiceField(choices=STATUS_CHOICES, widget=forms.RadioSelect)
    rating = forms.IntegerField(min_value=1, max_value=5, required=False,
                                 widget=forms.NumberInput(attrs={'min': 1, 'max': 5}))
    supervisor_feedback = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Write feedback for the student...'}),
        required=False, label="Feedback / Comment"
    )


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['message']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Write your feedback to the student...'})
        }


class VisitScheduleForm(forms.ModelForm):
    class Meta:
        model = VisitSchedule
        fields = ['student', 'visit_date', 'visit_time', 'purpose', 'notes']
        widgets = {
            'visit_date': forms.DateInput(attrs={'type': 'date'}),
            'visit_time': forms.TimeInput(attrs={'type': 'time'}),
            'purpose': forms.TextInput(attrs={'placeholder': 'Purpose of visit'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Additional notes (optional)'}),
        }

    def __init__(self, supervisor=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if supervisor:
            self.fields['student'].queryset = User.objects.filter(
                role='student',
                student_profile__school_supervisor=supervisor
            )


# ── Admin Forms ───────────────────────────────────────────────────────────────

class AssignSupervisorsForm(forms.Form):
    school_supervisor = forms.ModelChoiceField(
        queryset=User.objects.filter(role='school_supervisor'),
        required=False, empty_label="— Unassigned —"
    )
    industry_supervisor = forms.ModelChoiceField(
        queryset=User.objects.filter(role='industry_supervisor'),
        required=False, empty_label="— Unassigned —"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['school_supervisor'].queryset = User.objects.filter(role='school_supervisor')
        self.fields['industry_supervisor'].queryset = User.objects.filter(role='industry_supervisor')


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name']
        widgets = {'name': forms.TextInput(attrs={'placeholder': 'Department name'})}