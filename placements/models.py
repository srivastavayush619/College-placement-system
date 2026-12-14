"""Database models for the College Placement Management System."""

import os
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone


COURSE_CHOICES = [
    ("B.Tech", "B.Tech"),
    ("M.Tech", "M.Tech"),
    ("BCA", "BCA"),
    ("MCA", "MCA"),
    ("BBA", "BBA"),
    ("MBA", "MBA"),
    ("B.Sc", "B.Sc"),
    ("B.Com", "B.Com"),
]

BRANCH_CHOICES = [
    ("CSE", "CSE - Computer Science & Engineering"),
    ("IT", "IT - Information Technology"),
    ("AIDS", "AI & DS - Artificial Intelligence & Data Science"),
    ("AIML", "AI & ML - Artificial Intelligence & Machine Learning"),
    ("CyberSecurity", "CS - Cyber Security"),
    ("ECE", "ECE - Electronics & Communication"),
    ("EEE", "EEE - Electrical & Electronics"),
    ("ME", "ME - Mechanical Engineering"),
    ("CE", "CE - Civil Engineering"),
    ("BCA", "BCA - Bachelor of Computer Applications"),
    ("MCA", "MCA - Master of Computer Applications"),
    ("DS", "DS - Data Science & Analytics"),
    ("FIN", "FIN - Finance & Accounting"),
    ("MKT", "MKT - Marketing & HR"),
    ("General", "General / Management"),
]

SECTION_CHOICES = [
    ("A", "Section A"),
    ("B", "Section B"),
    ("C", "Section C"),
    ("D", "Section D"),
]


def _read_magic_bytes(file_field, length=8):
    """Read leading bytes from an uploaded file without losing stream position."""
    pos = file_field.tell() if hasattr(file_field, "tell") else 0
    file_field.seek(0)
    header = file_field.read(length)
    file_field.seek(pos)
    return header


def validate_pdf_file(value):
    """Validate that uploaded resume files are genuine PDFs within 5 MB."""
    ext = os.path.splitext(value.name)[1].lower()
    if ext != ".pdf":
        raise ValidationError("Only PDF (.pdf) files are allowed for resumes.")
    if value.size > 5 * 1024 * 1024:
        raise ValidationError("Resume file size must not exceed 5 MB.")
    header = _read_magic_bytes(value, 5)
    if not header.startswith(b"%PDF-"):
        raise ValidationError("Invalid PDF content detected. Please upload a genuine PDF file.")


def validate_offer_letter_file(value):
    """Validate that uploaded offer letters are genuine PDF/DOC/DOCX within 5 MB."""
    ext = os.path.splitext(value.name)[1].lower()
    if ext not in {".pdf", ".doc", ".docx"}:
        raise ValidationError("Offer letter must be a PDF, DOC, or DOCX file.")
    if value.size > 5 * 1024 * 1024:
        raise ValidationError("Offer letter file size must not exceed 5 MB.")
    header = _read_magic_bytes(value, 8)
    if ext == ".pdf" and not header.startswith(b"%PDF-"):
        raise ValidationError("Invalid PDF content detected in offer letter.")
    if ext == ".docx" and not header.startswith(b"PK\x03\x04"):
        raise ValidationError("Invalid DOCX content detected in offer letter.")
    if ext == ".doc" and not header.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        raise ValidationError("Invalid DOC content detected in offer letter.")


validate_numeric_roll_no = RegexValidator(
    regex=r"^\d{1,15}$",
    message="Roll Number must contain numeric digits only (1 to 15 digits).",
)

validate_alphanumeric_username = RegexValidator(
    regex=r"^[a-zA-Z0-9_]+$",
    message="Username must contain alphanumeric characters and underscores only.",
)


class CompanyCategory(models.TextChoices):
    MASS = "Mass", "Mass"
    CORE = "Core", "Core"
    DREAM = "Dream", "Dream"


CATEGORY_RANK = {
    CompanyCategory.MASS: 1,
    CompanyCategory.CORE: 2,
    CompanyCategory.DREAM: 3,
}


class User(AbstractUser):
    """Custom user supporting 3 RBAC roles: Student, Placement Admin, College Management."""

    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        PLACEMENT_ADMIN = "PLACEMENT_ADMIN", "Placement Department Admin"
        MANAGEMENT = "MANAGEMENT", "College Management"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        db_index=True,
    )
    staff_id = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True,
    )
    mobile_number = models.CharField(max_length=20, blank=True, default="")
    is_approved = models.BooleanField(default=False, db_index=True)
    is_main_admin = models.BooleanField(default=False, db_index=True)
    active_session_token = models.CharField(max_length=64, blank=True, default="")

    def save(self, *args, **kwargs):
        if self.staff_id is not None:
            cleaned_staff = self.staff_id.strip().upper()
            self.staff_id = cleaned_staff if cleaned_staff else None
        if self.role != self.Role.PLACEMENT_ADMIN or self.is_superuser or self.is_main_admin:
            self.is_approved = True
        super().save(*args, **kwargs)

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_placement_admin(self):
        return self.role == self.Role.PLACEMENT_ADMIN

    @property
    def is_management(self):
        return self.role == self.Role.MANAGEMENT

    @property
    def can_approve_admins(self):
        return (self.is_placement_admin and self.is_main_admin) or self.is_superuser

    def get_dashboard_url_name(self):
        if self.role == self.Role.PLACEMENT_ADMIN:
            return "placements:admin_dashboard"
        if self.role == self.Role.MANAGEMENT:
            return "placements:management_dashboard"
        return "placements:student_dashboard"

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class StudentProfile(models.Model):
    """Academic and placement profile for a Student user."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    roll_no = models.CharField(
        max_length=15,
        unique=True,
        validators=[validate_numeric_roll_no],
    )
    course = models.CharField(max_length=20, choices=COURSE_CHOICES, db_index=True)
    branch = models.CharField(max_length=20, choices=BRANCH_CHOICES, db_index=True)
    section = models.CharField(max_length=10, default="A", db_index=True)
    cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(0.0), MaxValueValidator(10.0)],
    )
    active_backlogs = models.PositiveIntegerField(default=0)
    phone = models.CharField(max_length=20)
    resume = models.FileField(
        upload_to="resumes/%Y/%m/",
        validators=[validate_pdf_file],
        blank=True,
        null=True,
    )
    offer_count = models.PositiveIntegerField(default=0)
    highest_placed_category = models.CharField(
        max_length=10,
        choices=CompanyCategory.choices,
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["roll_no"]

    def save(self, *args, **kwargs):
        if self.section:
            self.section = self.section.strip().upper()
        if self.roll_no:
            self.roll_no = self.roll_no.strip()
        super().save(*args, **kwargs)

    def recalculate_placement_status(self, save=True):
        """Synchronize offer_count and highest_placed_category from Placed applications."""
        placed_apps = self.applications.filter(
            status=Application.Status.PLACED
        ).select_related("drive")

        count = 0
        best_category = None
        best_rank = 0
        for app in placed_apps:
            count += 1
            rank = CATEGORY_RANK.get(app.drive.category, 0)
            if rank > best_rank:
                best_rank = rank
                best_category = app.drive.category

        self.offer_count = count
        self.highest_placed_category = best_category
        if save:
            self.save(update_fields=["offer_count", "highest_placed_category", "updated_at"])
        return self.offer_count, self.highest_placed_category

    @property
    def is_placed(self):
        return self.offer_count > 0

    @property
    def full_name(self):
        name = self.user.get_full_name().strip()
        return name if name else self.user.username

    def __str__(self):
        return f"{self.roll_no} - {self.full_name}"


class CompanyDrive(models.Model):
    """On-campus recruitment drive created by Placement Department Admin."""

    company_name = models.CharField(max_length=150, db_index=True)
    job_role = models.CharField(max_length=150)
    job_description = models.TextField()
    package_lpa = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0.0)],
        help_text="Annual CTC in LPA",
    )
    category = models.CharField(
        max_length=10,
        choices=CompanyCategory.choices,
        db_index=True,
    )
    min_cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(0.0), MaxValueValidator(10.0)],
    )
    max_backlogs = models.PositiveIntegerField(default=0)
    eligible_courses = models.JSONField(default=list)
    eligible_branches = models.JSONField(default=list)
    drive_date = models.DateField()
    application_deadline = models.DateField()
    location = models.CharField(max_length=120, blank=True, default="On-Campus")
    is_active = models.BooleanField(default=True, db_index=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_drives",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-drive_date", "-created_at"]

    @property
    def is_ongoing(self):
        return self.is_active and self.application_deadline >= timezone.localdate()

    @property
    def category_rank(self):
        return CATEGORY_RANK.get(self.category, 0)

    def __str__(self):
        return f"{self.company_name} - {self.job_role} ({self.category})"


class Application(models.Model):
    """Student application for an on-campus CompanyDrive."""

    class Status(models.TextChoices):
        APPLIED = "Applied", "Applied"
        SHORTLISTED = "Shortlisted", "Shortlisted"
        INTERVIEWED = "Interviewed", "Interviewed"
        PLACED = "Placed", "Placed"
        REJECTED = "Rejected", "Rejected"

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    drive = models.ForeignKey(
        CompanyDrive,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.APPLIED,
        db_index=True,
    )
    offer_letter = models.FileField(
        upload_to="offer_letters/on_campus/%Y/%m/",
        validators=[validate_offer_letter_file],
        blank=True,
        null=True,
    )
    remarks = models.TextField(blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "drive"],
                name="unique_student_drive_application",
            )
        ]

    def __str__(self):
        return f"{self.student.roll_no} -> {self.drive.company_name} ({self.status})"


class OffCampusApplication(models.Model):
    """Personal off-campus job application tracked by Student or recorded by Admin."""

    class Status(models.TextChoices):
        APPLIED = "Applied", "Applied"
        SHORTLISTED = "Shortlisted", "Shortlisted"
        INTERVIEWED = "Interviewed", "Interviewed"
        PLACED = "Placed", "Placed"
        REJECTED = "Rejected", "Rejected"

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="offcampus_applications",
    )
    company_name = models.CharField(max_length=150, db_index=True)
    role = models.CharField(max_length=150)
    package_lpa = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0.0)],
    )
    applied_date = models.DateField(default=timezone.localdate)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.APPLIED,
        db_index=True,
    )
    offer_letter = models.FileField(
        upload_to="offer_letters/off_campus/%Y/%m/",
        validators=[validate_offer_letter_file],
        blank=True,
        null=True,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-applied_date", "-created_at"]

    def __str__(self):
        return f"{self.student.roll_no} - {self.company_name} ({self.status})"


class SupportQuery(models.Model):
    """Student support question and official Placement Admin reply thread."""

    class Category(models.TextChoices):
        ELIGIBILITY = "Eligibility", "Drive Eligibility / Criteria"
        PROFILE = "Profile", "Profile / Roll Number / Resume"
        APPLICATION = "Application", "Application / Interview Status"
        OFFER = "Offer", "Offer Letter / Policy"
        TECHNICAL = "Technical", "Technical / Account Issue"
        OTHER = "Other", "Other"

    class Status(models.TextChoices):
        OPEN = "Open", "Open (Awaiting Reply)"
        REPLIED = "Replied", "Replied"
        RESOLVED = "Resolved", "Resolved"

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="support_queries",
    )
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.OTHER,
    )
    subject = models.CharField(max_length=180)
    question = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )
    admin_reply = models.TextField(blank=True)
    replied_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replied_support_queries",
    )
    replied_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.student.roll_no} - {self.subject} ({self.status})"
