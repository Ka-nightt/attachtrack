from django.contrib import admin
from .models import (
    User, StudentProfile, SchoolSupervisorProfile,
    IndustrySupervisorProfile, LogEntry, Evidence,
    AttendanceRecord, Feedback, VisitSchedule, Department
)

admin.site.register(User)
admin.site.register(StudentProfile)
admin.site.register(SchoolSupervisorProfile)
admin.site.register(IndustrySupervisorProfile)
admin.site.register(LogEntry)
admin.site.register(Evidence)
admin.site.register(AttendanceRecord)
admin.site.register(Feedback)
admin.site.register(VisitSchedule)
admin.site.register(Department)
