from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from common.models import BaseModel

DEFAULT_DEPARTMENTS = ["Masonry", "Carpentry", "Electrical & Plumbing", "Painting", "Other"]
MONEY = dict(max_digits=12, decimal_places=2)


class Department(BaseModel):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class Labourer(BaseModel):
    """The person. Belongs to the contractor (user), can work on many sites."""
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="labourers"
    )
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15, blank=True)
    address = models.CharField(max_length=255, blank=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="labourers")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.department})"


class Assignment(BaseModel):
    """A labourer working on one site, with that site's wage terms."""

    class WageType(models.TextChoices):
        DAILY = "daily", "Daily"
        WEEKLY = "weekly", "Weekly"

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="assignments")
    labourer = models.ForeignKey(Labourer, on_delete=models.CASCADE, related_name="assignments")
    wage_type = models.CharField(max_length=10, choices=WageType.choices, default=WageType.DAILY)
    wage_rate = models.DecimalField(validators=[MinValueValidator(Decimal("0.01"))], **MONEY)
    working_days_per_week = models.PositiveSmallIntegerField(default=6)  # used to prorate weekly wages
    start_date = models.DateField(default=timezone.localdate)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["labourer__name"]
        constraints = [
            models.UniqueConstraint(fields=["project", "labourer"], name="one_assignment_per_site")
        ]

    @property
    def day_rate(self):
        """What one full day of work earns."""
        if self.wage_type == self.WageType.DAILY:
            return self.wage_rate
        return (self.wage_rate / self.working_days_per_week).quantize(Decimal("0.01"))

    def __str__(self):
        return f"{self.labourer.name} @ {self.project.name}"


class Attendance(BaseModel):
    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        HALF_DAY = "half_day", "Half day"
        ABSENT = "absent", "Absent"

    FRACTION = {Status.PRESENT: Decimal("1"), Status.HALF_DAY: Decimal("0.5"), Status.ABSENT: Decimal("0")}

    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="attendance")
    date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT)
    day_rate = models.DecimalField(editable=False, **MONEY)   # snapshot, so later rate changes don't rewrite history
    amount = models.DecimalField(editable=False, **MONEY)     # earned that day
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["assignment", "date"], name="one_attendance_per_day")
        ]

    def save(self, *args, **kwargs):
        if self._state.adding or not self.day_rate:
            self.day_rate = self.assignment.day_rate
        self.amount = (self.FRACTION[self.status] * self.day_rate).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)


class WagePayment(BaseModel):
    """Money actually handed over. Can be partial, or an advance (paid before it is earned)."""

    class Mode(models.TextChoices):
        CASH = "cash", "Cash"
        UPI = "upi", "UPI"
        BANK = "bank", "Bank transfer"

    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(validators=[MinValueValidator(Decimal("0.01"))], **MONEY)
    paid_on = models.DateField(default=timezone.localdate)
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.CASH)
    note = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["-paid_on", "-id"]