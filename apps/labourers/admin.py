from django.contrib import admin
from .models import Assignment, Attendance, Department, Labourer, WagePayment

admin.site.register(Department)
admin.site.register(Labourer)
admin.site.register(Assignment)
admin.site.register(Attendance)
admin.site.register(WagePayment)