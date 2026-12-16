from decimal import Decimal

from django.db import transaction
from django.db.models import DecimalField, F, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from common.mixins import ProjectScopedViewSetMixin
from .models import Assignment, Attendance, Department, Labourer, WagePayment
from .serializers import (
    AssignmentSerializer, AttendanceSerializer, BulkAttendanceSerializer,
    DepartmentSerializer, LabourerSerializer, WagePaymentSerializer,
)

ZERO = Value(Decimal("0.00"), output_field=DecimalField(max_digits=14, decimal_places=2))
DEC = DecimalField(max_digits=14, decimal_places=2)


def with_balance(qs):
    """Adds earned_total, paid_total and balance (earned - paid) to an Assignment queryset.
    Subqueries are used so the two sums never multiply each other."""
    earned = (Attendance.objects.filter(assignment=OuterRef("pk"))
              .values("assignment").annotate(t=Sum("amount")).values("t"))
    paid = (WagePayment.objects.filter(assignment=OuterRef("pk"))
            .values("assignment").annotate(t=Sum("amount")).values("t"))
    return qs.annotate(
        earned_total=Coalesce(Subquery(earned, output_field=DEC), ZERO, output_field=DEC),
        paid_total=Coalesce(Subquery(paid, output_field=DEC), ZERO, output_field=DEC),
    ).annotate(balance=F("earned_total") - F("paid_total"))


class DepartmentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None


class LabourerViewSet(viewsets.ModelViewSet):
    """The contractor's whole labour pool (all sites)."""
    serializer_class = LabourerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Labourer.objects.filter(created_by=self.request.user).select_related("department")

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class AssignmentViewSet(ProjectScopedViewSetMixin, viewsets.ModelViewSet):
    """Workers on ONE site, with their balance.  /api/projects/{id}/workers/"""
    queryset = Assignment.objects.all()
    serializer_class = AssignmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset().select_related("labourer__department")
        p = self.request.query_params
        if p.get("department"):
            qs = qs.filter(labourer__department_id=p["department"])
        if p.get("active") in ("true", "false"):
            qs = qs.filter(is_active=p["active"] == "true")
        return with_balance(qs)

    def _fresh(self, instance):
        return self.get_queryset().get(pk=instance.pk)

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        instance = ser.save()
        return Response(self.get_serializer(self._fresh(instance)).data, status=status.HTTP_201_CREATED)

    def perform_destroy(self, instance):
        # keep history: deactivate instead of deleting
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])

    @action(detail=False, methods=["get"])
    def summary(self, request, project_pk=None):
        """Dashboard numbers for this site."""
        rows = list(self.get_queryset().filter(is_active=True))
        by_dept = {}
        for r in rows:
            name = r.labourer.department.name
            by_dept[name] = by_dept.get(name, 0) + 1
        return Response({
            "workers": len(rows),
            "by_department": by_dept,
            "total_earned": sum(r.earned_total for r in rows),
            "total_paid": sum(r.paid_total for r in rows),
            "total_due": sum(r.balance for r in rows if r.balance > 0),
            "total_advance": -sum(r.balance for r in rows if r.balance < 0),
        })

    @action(detail=True, methods=["get"])
    def ledger(self, request, project_pk=None, pk=None):
        """Day-by-day statement for one worker with a running balance."""
        a = self.get_object()
        rows = []
        for att in a.attendance.exclude(status=Attendance.Status.ABSENT):
            rows.append((att.date, 0, f"Worked ({att.get_status_display()})", att.amount, Decimal("0")))
        for pay in a.payments.all():
            rows.append((pay.paid_on, 1, f"Paid via {pay.get_mode_display()}" + (f" - {pay.note}" if pay.note else ""),
                         Decimal("0"), pay.amount))
        rows.sort(key=lambda r: (r[0], r[1]))

        balance, entries = Decimal("0"), []
        for date, _, desc, earned, paid in rows:
            balance += earned - paid
            entries.append({"date": date, "description": desc, "earned": earned, "paid": paid, "balance": balance})
        return Response({
            "worker": a.labourer.name,
            "earned_total": a.earned_total, "paid_total": a.paid_total, "balance": a.balance,
            "entries": entries,
        })


class AttendanceViewSet(ProjectScopedViewSetMixin, viewsets.ModelViewSet):
    """/api/projects/{id}/attendance/?date=2026-12-16"""
    queryset = Attendance.objects.select_related("assignment__labourer")
    serializer_class = AttendanceSerializer
    permission_classes = [IsAuthenticated]
    project_field = "assignment__project"
    inject_project = False

    def get_queryset(self):
        qs = super().get_queryset()
        p = self.request.query_params
        if p.get("date"):
            qs = qs.filter(date=p["date"])
        if p.get("assignment"):
            qs = qs.filter(assignment_id=p["assignment"])
        if p.get("from"):
            qs = qs.filter(date__gte=p["from"])
        if p.get("to"):
            qs = qs.filter(date__lte=p["to"])
        return qs

    @action(detail=False, methods=["get"])
    def sheet(self, request, project_pk=None):
        """Everyone active on the site for one date, with their mark (null = not marked yet)."""
        date = request.query_params.get("date")
        if not date:
            return Response({"detail": "date is required (YYYY-MM-DD)."}, status=400)
        marks = {a.assignment_id: a for a in Attendance.objects.filter(
            assignment__project=self.get_project(), date=date)}
        workers = (Assignment.objects.filter(project=self.get_project(), is_active=True)
                   .select_related("labourer__department"))
        return Response([{
            "assignment": w.id,
            "name": w.labourer.name,
            "department_name": w.labourer.department.name,
            "day_rate": w.day_rate,
            "status": marks[w.id].status if w.id in marks else None,
            "amount": marks[w.id].amount if w.id in marks else None,
        } for w in workers])

    @action(detail=False, methods=["post"])
    def bulk(self, request, project_pk=None):
        """Mark a whole day in one call. Re-sending the same date updates the marks.
        { "date": "2026-12-16", "entries": [ {"assignment": 3, "status": "present"}, ... ] }"""
        ser = BulkAttendanceSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        date, entries = ser.validated_data["date"], ser.validated_data["entries"]

        valid = {a.id: a for a in Assignment.objects.filter(
            project=self.get_project(), id__in=[e["assignment"] for e in entries])}
        missing = [e["assignment"] for e in entries if e["assignment"] not in valid]
        if missing:
            return Response({"detail": f"Workers not on this project: {missing}"}, status=400)

        with transaction.atomic():
            for e in entries:
                att = Attendance.objects.filter(assignment_id=e["assignment"], date=date).first()
                if att:
                    att.status, att.note = e["status"], e["note"]
                else:
                    att = Attendance(assignment=valid[e["assignment"]], date=date,
                                     status=e["status"], note=e["note"])
                att.save()
        return Response({"saved": len(entries), "date": date})


class WagePaymentViewSet(ProjectScopedViewSetMixin, viewsets.ModelViewSet):
    """/api/projects/{id}/payments/   (partial payments and advances are both fine)"""
    queryset = WagePayment.objects.select_related("assignment__labourer")
    serializer_class = WagePaymentSerializer
    permission_classes = [IsAuthenticated]
    project_field = "assignment__project"
    inject_project = False

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get("assignment"):
            qs = qs.filter(assignment_id=self.request.query_params["assignment"])
        return qs

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)