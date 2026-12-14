"""DRF serializers for F-HIRE mobile and REST API endpoints."""

from decimal import Decimal
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from .models import (
    BRANCH_CHOICES,
    COURSE_CHOICES,
    SECTION_CHOICES,
    Application,
    CompanyDrive,
    OffCampusApplication,
    StudentProfile,
    SupportQuery,
    User,
    validate_numeric_roll_no,
    validate_pdf_file,
)


def _protected_api_file_url(request, file_field):
    """Build JWT-accessible /api/v1/files/<path> URL for uploaded resumes & offer letters."""
    if not file_field:
        return None
    rel_path = file_field.name.replace("\\", "/").lstrip("/")
    api_path = f"/api/v1/files/{rel_path}"
    return request.build_absolute_uri(api_path) if request else api_path


class UserSummarySerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "role",
            "role_display",
            "staff_id",
            "mobile_number",
            "is_main_admin",
        )
        read_only_fields = ("id", "username", "role", "role_display", "is_main_admin")

    def get_full_name(self, obj):
        return obj.get_full_name().strip() or obj.username

    def validate_email(self, value):
        email = value.strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("This email address is already in use.")
        return email

    def validate_staff_id(self, value):
        staff_id = (value or "").strip().upper()
        if not staff_id:
            return None
        qs = User.objects.filter(staff_id__iexact=staff_id)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("This Staff ID is already registered with another account.")
        return staff_id

    def validate_mobile_number(self, value):
        import re

        mobile = (value or "").strip()
        if mobile and not re.match(r"^\+?\d{7,15}$", mobile):
            raise serializers.ValidationError("Enter a valid mobile number (7 to 15 digits).")
        return mobile


class StudentProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", required=False)
    first_name = serializers.CharField(source="user.first_name", required=False)
    last_name = serializers.CharField(source="user.last_name", required=False)
    full_name = serializers.CharField(read_only=True)
    resume_url = serializers.SerializerMethodField()
    is_placed = serializers.BooleanField(read_only=True)

    class Meta:
        model = StudentProfile
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "full_name",
            "email",
            "roll_no",
            "course",
            "branch",
            "section",
            "cgpa",
            "active_backlogs",
            "phone",
            "resume",
            "resume_url",
            "offer_count",
            "highest_placed_category",
            "is_placed",
            "updated_at",
        )
        read_only_fields = ("offer_count", "highest_placed_category", "updated_at")
        extra_kwargs = {"resume": {"write_only": True, "required": False}}

    def get_resume_url(self, obj):
        return _protected_api_file_url(self.context.get("request"), obj.resume)

    def validate_roll_no(self, value):
        roll = value.strip()
        validate_numeric_roll_no(roll)
        qs = StudentProfile.objects.filter(roll_no=roll)
        user_qs = User.objects.filter(username=roll)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
            user_qs = user_qs.exclude(pk=self.instance.user_id)
        if qs.exists() or user_qs.exists():
            raise serializers.ValidationError(
                "This Roll Number is already registered with another account. "
                "Please contact placement officials."
            )
        return roll

    def validate_email(self, value):
        email = value.strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.instance:
            qs = qs.exclude(pk=self.instance.user_id)
        if qs.exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        user = instance.user
        for attr in ("first_name", "last_name", "email"):
            if attr in user_data:
                val = user_data[attr].strip()
                if attr == "email":
                    val = val.lower()
                setattr(user, attr, val)
        if user_data:
            user.save()

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if "roll_no" in validated_data and user.username != instance.roll_no:
            user.username = instance.roll_no
            user.save(update_fields=["username"])
        instance.save()
        return instance


class StudentRegisterAPISerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    roll_no = serializers.CharField(max_length=15, validators=[validate_numeric_roll_no])
    course = serializers.ChoiceField(choices=COURSE_CHOICES)
    branch = serializers.ChoiceField(choices=BRANCH_CHOICES)
    section = serializers.ChoiceField(choices=SECTION_CHOICES, default="A")
    cgpa = serializers.DecimalField(
        max_digits=4,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("10.00"),
    )
    active_backlogs = serializers.IntegerField(min_value=0, default=0)
    phone = serializers.CharField(max_length=20)
    resume = serializers.FileField(required=False, allow_null=True, validators=[validate_pdf_file])

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate_roll_no(self, value):
        roll = value.strip()
        if (
            StudentProfile.objects.filter(roll_no=roll).exists()
            or User.objects.filter(username=roll).exists()
        ):
            raise serializers.ValidationError(
                "This Roll Number is already registered with another account. "
                "Please contact placement officials."
            )
        return roll

    def validate_password(self, value):
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop("password")
        roll_no = validated_data["roll_no"]
        user = User.objects.create_user(
            username=roll_no,
            first_name=validated_data.pop("first_name").strip(),
            last_name=validated_data.pop("last_name").strip(),
            email=validated_data.pop("email"),
            password=password,
            role=User.Role.STUDENT,
            is_approved=True,
        )
        StudentProfile.objects.create(user=user, **validated_data)
        return user


class PasswordChangeAPISerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value):
        validate_password(value, self.context["request"].user)
        return value


class CompanyDriveSerializer(serializers.ModelSerializer):
    is_ongoing = serializers.BooleanField(read_only=True)
    applicant_count = serializers.IntegerField(read_only=True, default=0)
    placed_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = CompanyDrive
        fields = (
            "id",
            "company_name",
            "job_role",
            "job_description",
            "package_lpa",
            "category",
            "min_cgpa",
            "max_backlogs",
            "eligible_courses",
            "eligible_branches",
            "drive_date",
            "application_deadline",
            "location",
            "is_active",
            "is_ongoing",
            "applicant_count",
            "placed_count",
            "created_at",
        )

    def validate_eligible_courses(self, value):
        valid = {c[0] for c in COURSE_CHOICES}
        if not isinstance(value, list) or not value:
            raise serializers.ValidationError("Select at least one eligible course.")
        invalid = [x for x in value if x not in valid]
        if invalid:
            raise serializers.ValidationError(f"Invalid courses: {', '.join(invalid)}")
        return value

    def validate_eligible_branches(self, value):
        valid = {b[0] for b in BRANCH_CHOICES}
        if not isinstance(value, list) or not value:
            raise serializers.ValidationError("Select at least one eligible branch.")
        invalid = [x for x in value if x not in valid]
        if invalid:
            raise serializers.ValidationError(f"Invalid branches: {', '.join(invalid)}")
        return value


class ApplicationSerializer(serializers.ModelSerializer):
    student_id = serializers.IntegerField(source="student.id", read_only=True)
    student_roll_no = serializers.CharField(source="student.roll_no", read_only=True)
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    student_username = serializers.CharField(source="student.user.username", read_only=True)
    student_course = serializers.CharField(source="student.course", read_only=True)
    student_branch = serializers.CharField(source="student.branch", read_only=True)
    student_cgpa = serializers.DecimalField(source="student.cgpa", max_digits=4, decimal_places=2, read_only=True)
    student_offer_count = serializers.IntegerField(source="student.offer_count", read_only=True)
    drive_id = serializers.IntegerField(source="drive.id", read_only=True)
    company_name = serializers.CharField(source="drive.company_name", read_only=True)
    job_role = serializers.CharField(source="drive.job_role", read_only=True)
    category = serializers.CharField(source="drive.category", read_only=True)
    package_lpa = serializers.DecimalField(source="drive.package_lpa", max_digits=6, decimal_places=2, read_only=True)
    offer_letter_url = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = (
            "id",
            "student_id",
            "student_roll_no",
            "student_name",
            "student_username",
            "student_course",
            "student_branch",
            "student_cgpa",
            "student_offer_count",
            "drive_id",
            "company_name",
            "job_role",
            "category",
            "package_lpa",
            "status",
            "remarks",
            "offer_letter",
            "offer_letter_url",
            "applied_at",
            "updated_at",
        )
        extra_kwargs = {"offer_letter": {"write_only": True, "required": False}}

    def get_offer_letter_url(self, obj):
        return _protected_api_file_url(self.context.get("request"), obj.offer_letter)


class OffCampusApplicationSerializer(serializers.ModelSerializer):
    student_roll_no = serializers.CharField(source="student.roll_no", read_only=True)
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    student_course = serializers.CharField(source="student.course", read_only=True)
    student_branch = serializers.CharField(source="student.branch", read_only=True)
    student_section = serializers.CharField(source="student.section", read_only=True)
    offer_letter_url = serializers.SerializerMethodField()

    class Meta:
        model = OffCampusApplication
        fields = (
            "id",
            "student",
            "student_roll_no",
            "student_name",
            "student_course",
            "student_branch",
            "student_section",
            "company_name",
            "role",
            "package_lpa",
            "applied_date",
            "status",
            "offer_letter",
            "offer_letter_url",
            "notes",
            "created_at",
            "updated_at",
        )
        extra_kwargs = {
            "offer_letter": {"write_only": True, "required": False},
            "student": {"required": False},
        }

    def get_offer_letter_url(self, obj):
        return _protected_api_file_url(self.context.get("request"), obj.offer_letter)


class SupportQuerySerializer(serializers.ModelSerializer):
    student_roll_no = serializers.CharField(source="student.roll_no", read_only=True)
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    student_course = serializers.CharField(source="student.course", read_only=True)
    student_branch = serializers.CharField(source="student.branch", read_only=True)
    replied_by_name = serializers.SerializerMethodField()

    class Meta:
        model = SupportQuery
        fields = (
            "id",
            "student",
            "student_roll_no",
            "student_name",
            "student_course",
            "student_branch",
            "category",
            "subject",
            "question",
            "status",
            "admin_reply",
            "replied_by",
            "replied_by_name",
            "replied_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "student",
            "status",
            "admin_reply",
            "replied_by",
            "replied_at",
            "created_at",
            "updated_at",
        )

    def get_replied_by_name(self, obj):
        if not obj.replied_by:
            return None
        return obj.replied_by.get_full_name().strip() or obj.replied_by.username
