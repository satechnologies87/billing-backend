from rest_framework import serializers

from .models import Assignment, Attendance, Department, Labourer, WagePayment

MONEY = dict(max_digits=14, decimal_places=2, read_only=True)


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name"]


class LabourerSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Labourer
        fields = ["id", "name", "phone", "address", "department", "department_name", "is_active"]


class AssignmentSerializer(serializers.ModelSerializer):
    """
    Add a worker to a site. Two ways:
      existing person -> { "labourer_id": 5, "wage_type": "daily", "wage_rate": 700 }
      new person      -> { "name": "Ravi", "phone": "98...", "department": 1, "wage_type": "daily", "wage_rate": 700 }
    """
    # write-only inputs
    labourer_id = serializers.PrimaryKeyRelatedField(queryset=Labourer.objects.all(), required=False, write_only=True)
    name = serializers.CharField(required=False, write_only=True)
    phone = serializers.CharField(required=False, allow_blank=True, write_only=True)
    department = serializers.PrimaryKeyRelatedField(queryset=Department.objects.all(), required=False, write_only=True)

    # read-only outputs
    labourer = serializers.IntegerField(source="labourer_id", read_only=True)
    labourer_name = serializers.CharField(source="labourer.name", read_only=True)
    labourer_phone = serializers.CharField(source="labourer.phone", read_only=True)
    department_id = serializers.IntegerField(source="labourer.department_id", read_only=True)
    department_name = serializers.CharField(source="labourer.department.name", read_only=True)
    day_rate = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    earned_total = serializers.DecimalField(**MONEY)
    paid_total = serializers.DecimalField(**MONEY)
    balance = serializers.DecimalField(**MONEY)  # >0 we owe them, <0 advance given

    class Meta:
        model = Assignment
        fields = [
            "id", "labourer", "labourer_id", "name", "phone", "department",
            "labourer_name", "labourer_phone", "department_id", "department_name",
            "wage_type", "wage_rate", "working_days_per_week", "day_rate",
            "start_date", "end_date", "is_active",
            "earned_total", "paid_total", "balance",
        ]
        read_only_fields = ["id"]

    def validate_labourer_id(self, labourer):
        if labourer.created_by_id != self.context["request"].user.id:
            raise serializers.ValidationError("Labourer not found.")
        return labourer

    def validate(self, attrs):
        if self.instance is None and "labourer_id" not in attrs:
            if not attrs.get("name") or not attrs.get("department"):
                raise serializers.ValidationError("Send labourer_id, or name and department for a new labourer.")
        return attrs

    def create(self, validated):
        request = self.context["request"]
        project = self.context["view"].get_project()
        labourer = validated.pop("labourer_id", None)
        name, phone, dept = validated.pop("name", None), validated.pop("phone", ""), validated.pop("department", None)

        if labourer is None:
            labourer = Labourer.objects.create(created_by=request.user, name=name, phone=phone, department=dept)

        existing = Assignment.objects.filter(project=project, labourer=labourer).first()
        if existing and existing.is_active:
            raise serializers.ValidationError({"labourer_id": "Already working on this site."})
        if existing:  # rejoining: reactivate with new terms
            for k, v in {**validated, "is_active": True, "end_date": None}.items():
                setattr(existing, k, v)
            existing.save()
            return existing
        return Assignment.objects.create(project=project, labourer=labourer, **validated)

    def update(self, instance, validated):
        validated.pop("labourer_id", None)
        person = instance.labourer
        for field in ("name", "phone", "department"):
            if field in validated:
                setattr(person, field, validated.pop(field))
        person.save()
        return super().update(instance, validated)


class AttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = ["id", "assignment", "date", "status", "day_rate", "amount", "note"]
        read_only_fields = ["id", "day_rate", "amount"]

    def validate_assignment(self, assignment):
        if assignment.project_id != self.context["view"].get_project().id:
            raise serializers.ValidationError("This worker is not on this project.")
        return assignment


class BulkAttendanceEntrySerializer(serializers.Serializer):
    assignment = serializers.IntegerField()
    status = serializers.ChoiceField(choices=Attendance.Status.choices)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class BulkAttendanceSerializer(serializers.Serializer):
    date = serializers.DateField()
    entries = BulkAttendanceEntrySerializer(many=True)


class WagePaymentSerializer(serializers.ModelSerializer):
    worker_name = serializers.CharField(source="assignment.labourer.name", read_only=True)

    class Meta:
        model = WagePayment
        fields = ["id", "assignment", "worker_name", "amount", "paid_on", "mode", "note", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_assignment(self, assignment):
        if assignment.project_id != self.context["view"].get_project().id:
            raise serializers.ValidationError("This worker is not on this project.")
        return assignment