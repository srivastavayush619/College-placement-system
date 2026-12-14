"""Django Admin configuration for placements models."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Application, CompanyDrive, OffCampusApplication, StudentProfile, SupportQuery, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "role", "staff_id", "is_approved", "is_main_admin", "is_staff")
    list_filter = ("role", "is_approved", "is_main_admin", "is_staff", "is_superuser", "is_active")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Placement Role & Approval", {"fields": ("role", "staff_id", "mobile_number", "is_approved", "is_main_admin")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Placement Role & Approval", {"fields": ("role", "staff_id", "mobile_number", "is_approved", "is_main_admin")}),
    )


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = (
        "roll_no",
        "full_name",
        "course",
        "branch",
        "section",
        "cgpa",
        "active_backlogs",
        "offer_count",
        "highest_placed_category",
    )
    list_filter = ("course", "branch", "section", "highest_placed_category")
    search_fields = ("roll_no", "user__username", "user__first_name", "user__last_name")


@admin.register(CompanyDrive)
class CompanyDriveAdmin(admin.ModelAdmin):
    list_display = (
        "company_name",
        "job_role",
        "category",
        "package_lpa",
        "min_cgpa",
        "max_backlogs",
        "drive_date",
        "application_deadline",
        "is_active",
    )
    list_filter = ("category", "is_active", "drive_date")
    search_fields = ("company_name", "job_role")


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("student", "drive", "status", "applied_at", "updated_at")
    list_filter = ("status", "drive__category")
    search_fields = ("student__roll_no", "student__user__username", "drive__company_name")


@admin.register(OffCampusApplication)
class OffCampusApplicationAdmin(admin.ModelAdmin):
    list_display = ("student", "company_name", "role", "package_lpa", "status", "applied_date")
    list_filter = ("status", "applied_date")
    search_fields = ("student__roll_no", "student__user__username", "company_name")


@admin.register(SupportQuery)
class SupportQueryAdmin(admin.ModelAdmin):
    list_display = ("student", "category", "subject", "status", "replied_by", "created_at")
    list_filter = ("status", "category", "created_at")
    search_fields = ("student__roll_no", "student__user__first_name", "subject", "question", "admin_reply")
