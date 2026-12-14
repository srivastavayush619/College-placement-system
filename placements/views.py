"""Views for authentication, Student, Placement Admin, and College Management modules."""

import csv
import hashlib
import mimetypes
import os
import posixpath
import uuid
from pathlib import Path
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .decorators import role_required
from .forms import (
    AdminRegistrationForm,
    AdminStudentCreateForm,
    AdminStudentUpdateForm,
    AdminSupportReplyForm,
    ApplicationStatusUpdateForm,
    CompanyDriveForm,
    OffCampusAdminForm,
    OffCampusFilterForm,
    OffCampusStudentForm,
    StaffAccountProfileUpdateForm,
    StudentFilterForm,
    StudentProfileUpdateForm,
    StudentRegistrationForm,
    StudentSupportQueryForm,
    StyledAuthenticationForm,
    StyledPasswordChangeForm,
    UserProfileUpdateForm,
)
from .models import (
    BRANCH_CHOICES,
    Application,
    CompanyCategory,
    CompanyDrive,
    OffCampusApplication,
    StudentProfile,
    SupportQuery,
    User,
)
from .services import (
    PlacementPolicyError,
    apply_to_drive,
    build_analytics_data,
    evaluate_student_drive_eligibility,
    filter_offcampus_queryset,
    filter_students_queryset,
)


# ---------------------------------------------------------------------------
# Authentication & Shared Views
# ---------------------------------------------------------------------------


def _csv_safe(value):
    """Prevent CSV formula injection when exporting user-supplied text to Excel."""
    text = str(value) if value is not None else ""
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def _login_rate_limit_key(request, username):
    ip = (
        request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
        or request.META.get("REMOTE_ADDR", "unknown")
    )
    digest = hashlib.sha256(f"{ip}:{(username or '').lower()}".encode("utf-8")).hexdigest()
    return f"login_fail:{digest}"


def _safe_next_url(request, fallback_url_name):
    """Return a safe internal redirect URL from POST/GET 'next', or reverse fallback."""
    candidate = (request.POST.get("next") or request.GET.get("next") or "").strip()
    if candidate and url_has_allowed_host_and_scheme(
        candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return reverse(fallback_url_name)


def home_view(request):
    if request.user.is_authenticated:
        return redirect("placements:dashboard_redirect")
    return redirect("placements:login")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("placements:dashboard_redirect")

    form = StyledAuthenticationForm(request, data=request.POST or None)
    if request.method == "POST":
        attempted_user = request.POST.get("username", "").strip()
        rl_key = _login_rate_limit_key(request, attempted_user)
        failures = cache.get(rl_key, 0)
        if failures >= 8:
            messages.error(
                request,
                "Too many failed login attempts. Please wait 5 minutes before trying again.",
            )
            return render(request, "auth/login.html", {"form": form}, status=429)

        if form.is_valid():
            cache.delete(rl_key)
            user = form.get_user()
            login(request, user)
            messages.success(
                request,
                f"Welcome back, {user.get_full_name().strip() or user.username}!",
            )
            next_url = _safe_next_url(request, user.get_dashboard_url_name())
            return redirect(next_url)

        unapproved_errs = [
            err for err in form.non_field_errors().as_data() if err.code == "unapproved_admin"
        ]
        if unapproved_errs:
            messages.warning(request, unapproved_errs[0].message)
        else:
            cache.set(rl_key, failures + 1, timeout=300)
            messages.error(
                request,
                "Invalid Roll Number / Username or password. Please try again.",
            )

    return render(
        request,
        "auth/login.html",
        {
            "form": form,
            "google_site_verification": os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip(),
        },
    )


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out securely.")
    return redirect("placements:login")


def register_student_view(request):
    if request.user.is_authenticated:
        return redirect("placements:dashboard_redirect")

    form = StudentRegistrationForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                "Registration successful! Your student profile is ready.",
            )
            return redirect("placements:student_dashboard")
        messages.error(request, "Please correct the errors highlighted below.")

    return render(
        request,
        "auth/register.html",
        {
            "form": form,
            "google_site_verification": os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip(),
        },
    )


def register_admin_view(request):
    if request.user.is_authenticated:
        return redirect("placements:dashboard_redirect")

    form = AdminRegistrationForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.info(
                request,
                "Admin account created! Your account is pending approval from the Main Placement Admin before you can log in.",
            )
            return redirect("placements:login")
        messages.error(request, "Please correct the errors highlighted below.")

    return render(request, "auth/register_admin.html", {"form": form})


@login_required
def password_change_view(request):
    form = StyledPasswordChangeForm(user=request.user, data=request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            user = form.save()
            new_token = uuid.uuid4().hex
            User.objects.filter(pk=user.pk).update(active_session_token=new_token)
            user.active_session_token = new_token
            request.session["active_session_token"] = new_token
            update_session_auth_hash(request, user)
            messages.success(request, "Your password has been updated successfully.")
            return redirect(user.get_dashboard_url_name())
        messages.error(request, "Could not update password. Please check the form errors.")

    return render(request, "auth/password_change.html", {"form": form})


@login_required
def account_profile_view(request):
    """Profile management view for Placement Admins, approved Admins, and College Management."""
    if request.user.is_student:
        return redirect("placements:student_profile")

    form = StaffAccountProfileUpdateForm(request.POST or None, instance=request.user)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect("placements:account_profile")
        messages.error(request, "Please fix the profile errors below.")

    return render(
        request,
        "shared/account_profile.html",
        {"form": form, "account_user": request.user},
    )


@login_required
def dashboard_redirect_view(request):
    return redirect(request.user.get_dashboard_url_name())


@login_required
def policy_view(request):
    return render(request, "shared/policy.html")


def service_worker_view(request):
    return render(request, "pwa/sw.js", content_type="application/javascript")


def offline_view(request):
    return render(request, "pwa/offline.html")


def healthz_view(request):
    """Lightweight zero-DB health endpoint for Render checks and keep-alive pings."""
    return JsonResponse({"status": "ok", "app": "F-HIRE"})


def robots_txt_view(request):
    sitemap_url = request.build_absolute_uri(reverse("placements:sitemap_xml"))
    content = (
        "User-agent: *\n"
        "Allow: /login/\n"
        "Allow: /register/\n"
        "Disallow: /student/\n"
        "Disallow: /placement-admin/\n"
        "Disallow: /management/\n"
        "Disallow: /api/\n"
        "Disallow: /media/\n"
        "Disallow: /django-admin/\n"
        f"Sitemap: {sitemap_url}\n"
    )
    return HttpResponse(content, content_type="text/plain")


def sitemap_xml_view(request):
    urls = [
        request.build_absolute_uri(reverse("placements:login")),
        request.build_absolute_uri(reverse("placements:register")),
    ]
    items = "".join(
        f"<url><loc>{u}</loc><changefreq>weekly</changefreq><priority>0.8</priority></url>"
        for u in urls
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{items}</urlset>"
    )
    return HttpResponse(xml, content_type="application/xml")


@login_required
def protected_media_view(request, file_path):
    """Serve resumes and offer letters only to authenticated, authorized users."""
    normalized = posixpath.normpath(file_path.replace("\\", "/")).lstrip("/")
    if not normalized or normalized.startswith("../") or "/../" in normalized:
        raise Http404("File not found.")

    media_root = Path(settings.MEDIA_ROOT).resolve()
    target_path = (media_root / normalized).resolve()
    try:
        target_path.relative_to(media_root)
    except ValueError as exc:
        raise Http404("File not found.") from exc

    if not target_path.is_file():
        raise Http404("File not found.")

    user = request.user
    authorized = user.is_superuser or user.is_placement_admin or user.is_management
    if not authorized and user.is_student:
        profile = getattr(user, "student_profile", None)
        if profile is not None:
            own_resume = bool(profile.resume and profile.resume.name == normalized)
            own_oncampus = profile.applications.filter(offer_letter=normalized).exists()
            own_offcampus = profile.offcampus_applications.filter(offer_letter=normalized).exists()
            authorized = own_resume or own_oncampus or own_offcampus

    if not authorized:
        return render(request, "shared/403.html", status=403)

    content_type, _ = mimetypes.guess_type(str(target_path))
    response = FileResponse(
        open(target_path, "rb"),
        content_type=content_type or "application/octet-stream",
    )
    disposition = "inline" if target_path.suffix.lower() == ".pdf" else "attachment"
    response["Content-Disposition"] = f'{disposition}; filename="{target_path.name}"'
    response["X-Content-Type-Options"] = "nosniff"
    return response


# ---------------------------------------------------------------------------
# Student Module Views
# ---------------------------------------------------------------------------


def _get_student_profile_or_403(user):
    profile, _ = StudentProfile.objects.get_or_create(
        user=user,
        defaults={
            "roll_no": f"TEMP-{user.pk}",
            "course": "B.Tech",
            "branch": "CSE",
            "section": "A",
            "cgpa": 0,
            "active_backlogs": 0,
            "phone": "N/A",
        },
    )
    return profile


@role_required(User.Role.STUDENT)
def student_dashboard(request):
    student = _get_student_profile_or_403(request.user)
    today = timezone.localdate()

    ongoing_drives = CompanyDrive.objects.filter(
        is_active=True, application_deadline__gte=today
    ).order_by("application_deadline", "-drive_date")

    app_map = {
        app.drive_id: app
        for app in Application.objects.filter(student=student).select_related("drive")
    }

    drive_cards = []
    eligible_count = 0
    for drive in ongoing_drives:
        existing_app = app_map.get(drive.id)
        eligibility = evaluate_student_drive_eligibility(student, drive, existing_app)
        if eligibility.can_apply:
            eligible_count += 1
        drive_cards.append(
            {
                "drive": drive,
                "eligibility": eligibility,
                "application": existing_app,
            }
        )

    recent_applications = student.applications.select_related("drive")[:5]
    offcampus_count = student.offcampus_applications.count()

    context = {
        "student": student,
        "ongoing_count": ongoing_drives.count(),
        "eligible_count": eligible_count,
        "applications_count": len(app_map),
        "offcampus_count": offcampus_count,
        "drive_cards": drive_cards[:6],
        "recent_applications": recent_applications,
    }
    return render(request, "student/dashboard.html", context)


@role_required(User.Role.STUDENT)
def student_profile_view(request):
    student = _get_student_profile_or_403(request.user)
    user_form = UserProfileUpdateForm(request.POST or None, instance=request.user)
    profile_form = StudentProfileUpdateForm(
        request.POST or None, request.FILES or None, instance=student
    )

    if request.method == "POST":
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect("placements:student_profile")
        messages.error(request, "Please fix the profile errors below.")

    return render(
        request,
        "student/profile.html",
        {
            "student": student,
            "user_form": user_form,
            "profile_form": profile_form,
        },
    )


@role_required(User.Role.STUDENT)
def student_drives_view(request):
    student = _get_student_profile_or_403(request.user)
    today = timezone.localdate()

    scope = request.GET.get("scope", "ongoing")
    category = request.GET.get("category", "")
    search_q = request.GET.get("q", "").strip()

    drives_qs = CompanyDrive.objects.all()
    if scope == "ongoing":
        drives_qs = drives_qs.filter(is_active=True, application_deadline__gte=today)
    if category in {CompanyCategory.MASS, CompanyCategory.CORE, CompanyCategory.DREAM}:
        drives_qs = drives_qs.filter(category=category)
    if search_q:
        drives_qs = drives_qs.filter(
            Q(company_name__icontains=search_q) | Q(job_role__icontains=search_q)
        )

    app_map = {
        app.drive_id: app
        for app in Application.objects.filter(student=student).select_related("drive")
    }

    drive_items = []
    for drive in drives_qs:
        existing_app = app_map.get(drive.id)
        eligibility = evaluate_student_drive_eligibility(student, drive, existing_app)
        drive_items.append(
            {
                "drive": drive,
                "eligibility": eligibility,
                "application": existing_app,
            }
        )

    return render(
        request,
        "student/drives.html",
        {
            "student": student,
            "drive_items": drive_items,
            "scope": scope,
            "selected_category": category,
            "search_q": search_q,
            "categories": CompanyCategory.choices,
        },
    )


@role_required(User.Role.STUDENT)
def student_drive_detail_view(request, pk):
    student = _get_student_profile_or_403(request.user)
    drive = get_object_or_404(CompanyDrive, pk=pk)
    existing_app = Application.objects.filter(student=student, drive=drive).first()
    eligibility = evaluate_student_drive_eligibility(student, drive, existing_app)

    return render(
        request,
        "shared/drive_detail.html",
        {
            "drive": drive,
            "student": student,
            "eligibility": eligibility,
            "application": existing_app,
        },
    )


@role_required(User.Role.STUDENT)
@require_POST
def student_apply_drive_view(request, pk):
    student = _get_student_profile_or_403(request.user)
    drive = get_object_or_404(CompanyDrive, pk=pk)
    next_url = _safe_next_url(request, "placements:student_drives")

    try:
        apply_to_drive(student, drive)
        messages.success(
            request,
            f"Successfully applied to {drive.company_name} ({drive.job_role})!",
        )
    except PlacementPolicyError as exc:
        messages.error(request, f"Application blocked: {exc}")

    return redirect(next_url)


@role_required(User.Role.STUDENT)
def student_applications_view(request):
    student = _get_student_profile_or_403(request.user)
    applications = student.applications.select_related("drive").order_by("-applied_at")
    return render(
        request,
        "student/applications.html",
        {"student": student, "applications": applications},
    )


@role_required(User.Role.STUDENT)
def student_offcampus_view(request):
    student = _get_student_profile_or_403(request.user)
    form = OffCampusStudentForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if form.is_valid():
            record = form.save(commit=False)
            record.student = student
            record.save()
            messages.success(
                request,
                f"Off-campus application for {record.company_name} added.",
            )
            return redirect("placements:student_offcampus")
        messages.error(request, "Could not add off-campus application. Check the fields.")

    records = student.offcampus_applications.all()
    return render(
        request,
        "student/offcampus.html",
        {"student": student, "form": form, "records": records},
    )


@role_required(User.Role.STUDENT)
def student_offcampus_edit_view(request, pk):
    student = _get_student_profile_or_403(request.user)
    record = get_object_or_404(OffCampusApplication, pk=pk, student=student)
    form = OffCampusStudentForm(
        request.POST or None, request.FILES or None, instance=record
    )
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f"Updated off-campus application for {record.company_name}.",
            )
            return redirect("placements:student_offcampus")
        messages.error(request, "Please correct the errors below.")

    return render(
        request,
        "student/offcampus_edit.html",
        {"student": student, "record": record, "form": form},
    )


@role_required(User.Role.STUDENT)
@require_POST
def student_offcampus_delete_view(request, pk):
    student = _get_student_profile_or_403(request.user)
    record = get_object_or_404(OffCampusApplication, pk=pk, student=student)
    company_name = record.company_name
    record.delete()
    messages.info(request, f"Removed off-campus record for {company_name}.")
    return redirect("placements:student_offcampus")


@role_required(User.Role.STUDENT)
def student_support_view(request):
    student = _get_student_profile_or_403(request.user)
    form = StudentSupportQueryForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            query = form.save(commit=False)
            query.student = student
            query.status = SupportQuery.Status.OPEN
            query.save()
            messages.success(
                request,
                "Your question has been submitted to the Placement Support Desk.",
            )
            return redirect("placements:student_support")
        messages.error(request, "Please fix the errors in your question before submitting.")

    selected_status = request.GET.get("status", "").strip()
    search_q = request.GET.get("q", "").strip()
    queries_qs = SupportQuery.objects.filter(student=student).select_related("replied_by")
    if selected_status in {c[0] for c in SupportQuery.Status.choices}:
        queries_qs = queries_qs.filter(status=selected_status)
    if search_q:
        queries_qs = queries_qs.filter(
            Q(subject__icontains=search_q)
            | Q(question__icontains=search_q)
            | Q(admin_reply__icontains=search_q)
        )

    all_student_queries = SupportQuery.objects.filter(student=student)
    return render(
        request,
        "student/support.html",
        {
            "student": student,
            "form": form,
            "queries": queries_qs,
            "total_queries": all_student_queries.count(),
            "open_queries": all_student_queries.filter(status=SupportQuery.Status.OPEN).count(),
            "replied_queries": all_student_queries.exclude(status=SupportQuery.Status.OPEN).count(),
            "selected_status": selected_status,
            "search_q": search_q,
            "status_choices": SupportQuery.Status.choices,
        },
    )


# ---------------------------------------------------------------------------
# Placement Department Admin Module Views
# ---------------------------------------------------------------------------


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_dashboard(request):
    analytics = build_analytics_data()
    recent_drives = CompanyDrive.objects.annotate(
        applicant_count=Count("applications"),
        placed_count=Count(
            "applications",
            filter=Q(applications__status=Application.Status.PLACED),
        ),
    )[:5]
    recent_applications = Application.objects.select_related(
        "student__user", "drive"
    )[:6]

    pending_admins = (
        User.objects.filter(role=User.Role.PLACEMENT_ADMIN, is_approved=False).order_by("date_joined")
        if request.user.can_approve_admins
        else User.objects.none()
    )
    open_support_queries = SupportQuery.objects.filter(
        status=SupportQuery.Status.OPEN
    ).select_related("student__user")[:5]
    open_support_count = SupportQuery.objects.filter(status=SupportQuery.Status.OPEN).count()

    return render(
        request,
        "admin_panel/dashboard.html",
        {
            "kpis": analytics["kpis"],
            "branch_rows": analytics["branch_rows"],
            "course_rows": analytics["course_rows"],
            "chart_payload": analytics["chart_payload"],
            "recent_drives": recent_drives,
            "recent_applications": recent_applications,
            "pending_admins": pending_admins,
            "open_support_queries": open_support_queries,
            "open_support_count": open_support_count,
        },
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_analytics_view(request):
    analytics = build_analytics_data()
    return render(
        request,
        "shared/analytics.html",
        {
            "kpis": analytics["kpis"],
            "branch_rows": analytics["branch_rows"],
            "course_rows": analytics["course_rows"],
            "chart_payload": analytics["chart_payload"],
        },
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_drives_list_view(request):
    today = timezone.localdate()
    scope = request.GET.get("scope", "all")
    category = request.GET.get("category", "")
    search_q = request.GET.get("q", "").strip()

    drives_qs = CompanyDrive.objects.annotate(
        applicant_count=Count("applications"),
        placed_count=Count(
            "applications",
            filter=Q(applications__status=Application.Status.PLACED),
        ),
    )

    if scope == "ongoing":
        drives_qs = drives_qs.filter(is_active=True, application_deadline__gte=today)
    if category in {CompanyCategory.MASS, CompanyCategory.CORE, CompanyCategory.DREAM}:
        drives_qs = drives_qs.filter(category=category)
    if search_q:
        drives_qs = drives_qs.filter(
            Q(company_name__icontains=search_q) | Q(job_role__icontains=search_q)
        )

    return render(
        request,
        "admin_panel/drives_list.html",
        {
            "drives": drives_qs,
            "scope": scope,
            "selected_category": category,
            "search_q": search_q,
            "categories": CompanyCategory.choices,
        },
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_drive_create_view(request):
    form = CompanyDriveForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            drive = form.save(commit=False)
            drive.created_by = request.user
            drive.save()
            messages.success(
                request,
                f"Company drive '{drive.company_name} - {drive.job_role}' created.",
            )
            return redirect("placements:admin_drives_list")
        messages.error(request, "Please fix the errors in the drive form.")

    return render(
        request,
        "admin_panel/drive_form.html",
        {"form": form, "is_edit": False},
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_drive_update_view(request, pk):
    drive = get_object_or_404(CompanyDrive, pk=pk)
    form = CompanyDriveForm(request.POST or None, instance=drive)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated drive '{drive.company_name}'.")
            return redirect("placements:admin_drives_list")
        messages.error(request, "Could not update drive. Check the highlighted fields.")

    return render(
        request,
        "admin_panel/drive_form.html",
        {"form": form, "drive": drive, "is_edit": True},
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_drive_delete_view(request, pk):
    drive = get_object_or_404(CompanyDrive, pk=pk)
    if request.method == "POST":
        name = f"{drive.company_name} ({drive.job_role})"
        drive.delete()
        messages.success(request, f"Deleted drive '{name}'.")
        return redirect("placements:admin_drives_list")

    return render(request, "admin_panel/drive_confirm_delete.html", {"drive": drive})


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_drive_detail_view(request, pk):
    drive = get_object_or_404(CompanyDrive, pk=pk)
    applications = drive.applications.select_related("student__user").order_by(
        "student__roll_no"
    )
    return render(
        request,
        "shared/drive_detail.html",
        {
            "drive": drive,
            "applications": applications,
            "status_choices": Application.Status.choices,
        },
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_students_list_view(request):
    filter_form = StudentFilterForm(request.GET or None)
    students = filter_students_queryset(
        StudentProfile.objects.select_related("user").prefetch_related("applications__drive"),
        request.GET,
    )
    return render(
        request,
        "admin_panel/students_list.html",
        {
            "filter_form": filter_form,
            "students": students,
            "query_string": request.GET.urlencode(),
        },
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_students_export_csv_view(request):
    students = filter_students_queryset(
        StudentProfile.objects.select_related("user").prefetch_related("applications__drive"),
        request.GET,
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="filtered_students_placements.csv"'
    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow(
        [
            "Roll No",
            "Username",
            "Full Name",
            "Email",
            "Phone",
            "Course",
            "Branch",
            "Section",
            "CGPA",
            "Active Backlogs",
            "Offer Count",
            "Highest Placed Category",
            "Placed Companies",
        ]
    )

    for s in students:
        placed_companies = [
            f"{app.drive.company_name} ({app.drive.category} - {app.drive.package_lpa} LPA)"
            for app in s.applications.all()
            if app.status == Application.Status.PLACED
        ]
        writer.writerow(
            [
                _csv_safe(s.roll_no),
                _csv_safe(s.user.username),
                _csv_safe(s.full_name),
                _csv_safe(s.user.email),
                _csv_safe(s.phone),
                _csv_safe(s.course),
                _csv_safe(s.branch),
                _csv_safe(s.section),
                s.cgpa,
                s.active_backlogs,
                s.offer_count,
                _csv_safe(s.highest_placed_category or "Unplaced"),
                _csv_safe("; ".join(placed_companies) if placed_companies else "None"),
            ]
        )

    return response


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_student_detail_view(request, pk):
    student = get_object_or_404(
        StudentProfile.objects.select_related("user"), pk=pk
    )
    applications = student.applications.select_related("drive").order_by("-applied_at")
    offcampus_records = student.offcampus_applications.all()

    return render(
        request,
        "admin_panel/student_detail.html",
        {
            "student": student,
            "applications": applications,
            "offcampus_records": offcampus_records,
            "status_choices": Application.Status.choices,
        },
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_student_create_view(request):
    form = AdminStudentCreateForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if form.is_valid():
            user = form.save()
            messages.success(
                request,
                f"Student {user.get_full_name()} (Roll No: {user.username}) created successfully.",
            )
            return redirect("placements:admin_students_list")
        messages.error(request, "Could not create student. Please fix the highlighted errors.")

    return render(
        request,
        "admin_panel/student_form.html",
        {"form": form, "is_edit": False},
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_student_update_view(request, pk):
    student = get_object_or_404(StudentProfile.objects.select_related("user"), pk=pk)
    form = AdminStudentUpdateForm(
        request.POST or None, request.FILES or None, instance=student
    )
    if request.method == "POST":
        if form.is_valid():
            updated = form.save()
            messages.success(
                request,
                f"Updated student {updated.full_name} (Roll No: {updated.roll_no}).",
            )
            return redirect("placements:admin_student_detail", pk=updated.pk)
        messages.error(request, "Could not update student. Please check the highlighted errors.")

    return render(
        request,
        "admin_panel/student_form.html",
        {"form": form, "student": student, "is_edit": True},
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_student_delete_view(request, pk):
    student = get_object_or_404(StudentProfile.objects.select_related("user"), pk=pk)
    if request.method == "POST":
        label = f"{student.full_name} (Roll No: {student.roll_no})"
        student.user.delete()
        messages.success(
            request,
            f"Deleted student account {label}. Roll number is now available.",
        )
        return redirect("placements:admin_students_list")

    return render(request, "admin_panel/student_confirm_delete.html", {"student": student})


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_approvals_list_view(request):
    if not request.user.can_approve_admins:
        messages.error(request, "Only the Main Placement Admin can manage admin approvals.")
        return render(request, "shared/403.html", status=403)

    pending_admins = User.objects.filter(
        role=User.Role.PLACEMENT_ADMIN, is_approved=False
    ).order_by("date_joined")
    approved_admins = User.objects.filter(
        role=User.Role.PLACEMENT_ADMIN, is_approved=True
    ).order_by("-is_main_admin", "username")
    return render(
        request,
        "admin_panel/admin_approvals.html",
        {
            "pending_admins": pending_admins,
            "approved_admins": approved_admins,
        },
    )


@role_required(User.Role.PLACEMENT_ADMIN)
@require_POST
def admin_approve_user_view(request, pk):
    if not request.user.can_approve_admins:
        return render(request, "shared/403.html", status=403)

    target = get_object_or_404(User, pk=pk, role=User.Role.PLACEMENT_ADMIN)
    target.is_approved = True
    target.save(update_fields=["is_approved"])
    messages.success(
        request,
        f"Approved Placement Admin '{target.username}' (Staff ID: {target.staff_id or 'N/A'}).",
    )
    return redirect(_safe_next_url(request, "placements:admin_approvals_list"))


@role_required(User.Role.PLACEMENT_ADMIN)
@require_POST
def admin_reject_user_view(request, pk):
    if not request.user.can_approve_admins:
        return render(request, "shared/403.html", status=403)

    target = get_object_or_404(User, pk=pk, role=User.Role.PLACEMENT_ADMIN)
    if target.pk == request.user.pk or target.is_main_admin or target.is_superuser:
        messages.error(request, "Cannot delete the Main Placement Admin account.")
        return redirect(_safe_next_url(request, "placements:admin_approvals_list"))

    uname = target.username
    target.delete()
    messages.info(request, f"Rejected and removed admin account '{uname}'.")
    return redirect(_safe_next_url(request, "placements:admin_approvals_list"))


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_applications_list_view(request):
    applications = Application.objects.select_related("student__user", "drive")
    drive_id = request.GET.get("drive", "").strip()
    status = request.GET.get("status", "").strip()
    branch = request.GET.get("branch", "").strip()
    search_q = request.GET.get("q", "").strip()

    if drive_id.isdigit():
        applications = applications.filter(drive_id=int(drive_id))
    if status:
        applications = applications.filter(status=status)
    if branch:
        applications = applications.filter(student__branch=branch)
    if search_q:
        applications = applications.filter(
            Q(student__user__username__icontains=search_q)
            | Q(student__roll_no__icontains=search_q)
            | Q(drive__company_name__icontains=search_q)
        )

    return render(
        request,
        "admin_panel/applications_list.html",
        {
            "applications": applications,
            "drives": CompanyDrive.objects.order_by("company_name"),
            "status_choices": Application.Status.choices,
            "branch_choices": BRANCH_CHOICES,
            "selected_drive": drive_id,
            "selected_status": status,
            "selected_branch": branch,
            "search_q": search_q,
        },
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_application_update_view(request, pk):
    application = get_object_or_404(
        Application.objects.select_related("student__user", "drive"), pk=pk
    )
    next_url = _safe_next_url(request, "placements:admin_applications_list")
    form = ApplicationStatusUpdateForm(
        request.POST or None, request.FILES or None, instance=application
    )

    if request.method == "POST":
        if form.is_valid():
            updated_app = form.save()
            updated_app.student.recalculate_placement_status(save=True)
            messages.success(
                request,
                f"Updated {updated_app.student.roll_no} ({updated_app.drive.company_name}) "
                f"to '{updated_app.status}'. Offer count: {updated_app.student.offer_count}/2.",
            )
            return redirect(next_url)
        messages.error(request, "Could not update application. Please check the file or inputs.")

    return render(
        request,
        "admin_panel/application_update.html",
        {"application": application, "form": form, "next_url": next_url},
    )


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_offcampus_list_view(request):
    filter_form = OffCampusFilterForm(request.GET or None)
    add_form = OffCampusAdminForm(request.POST or None, request.FILES or None)

    if request.method == "POST":
        if add_form.is_valid():
            record = add_form.save()
            messages.success(
                request,
                f"Off-campus record added for {record.student.roll_no} at {record.company_name}.",
            )
            return redirect("placements:admin_offcampus_list")
        messages.error(request, "Could not add off-campus record. Check the fields.")

    records = filter_offcampus_queryset(
        OffCampusApplication.objects.select_related("student__user"),
        request.GET,
    )
    return render(
        request,
        "admin_panel/offcampus_list.html",
        {
            "filter_form": filter_form,
            "add_form": add_form,
            "records": records,
            "status_choices": OffCampusApplication.Status.choices,
        },
    )


@role_required(User.Role.PLACEMENT_ADMIN)
@require_POST
def admin_offcampus_update_status_view(request, pk):
    record = get_object_or_404(OffCampusApplication, pk=pk)
    new_status = request.POST.get("status", "").strip()
    valid_statuses = {choice[0] for choice in OffCampusApplication.Status.choices}
    if new_status in valid_statuses:
        record.status = new_status
        if "offer_letter" in request.FILES:
            record.offer_letter = request.FILES["offer_letter"]
        try:
            record.full_clean()
            record.save()
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
            return redirect("placements:admin_offcampus_list")
        messages.success(
            request,
            f"Updated off-campus status for {record.student.roll_no} to {record.status}.",
        )
    else:
        messages.error(request, "Invalid status selected.")
    return redirect("placements:admin_offcampus_list")


@role_required(User.Role.PLACEMENT_ADMIN)
def admin_support_list_view(request):
    selected_status = request.GET.get("status", "").strip()
    selected_category = request.GET.get("category", "").strip()
    search_q = request.GET.get("q", "").strip()

    queries_qs = SupportQuery.objects.select_related(
        "student__user", "replied_by"
    )
    if selected_status in {c[0] for c in SupportQuery.Status.choices}:
        queries_qs = queries_qs.filter(status=selected_status)
    if selected_category in {c[0] for c in SupportQuery.Category.choices}:
        queries_qs = queries_qs.filter(category=selected_category)
    if search_q:
        queries_qs = queries_qs.filter(
            Q(student__roll_no__icontains=search_q)
            | Q(student__user__first_name__icontains=search_q)
            | Q(student__user__last_name__icontains=search_q)
            | Q(subject__icontains=search_q)
            | Q(question__icontains=search_q)
            | Q(admin_reply__icontains=search_q)
        )

    all_queries = SupportQuery.objects.all()
    return render(
        request,
        "admin_panel/support_list.html",
        {
            "queries": queries_qs,
            "total_queries": all_queries.count(),
            "open_queries": all_queries.filter(status=SupportQuery.Status.OPEN).count(),
            "replied_queries": all_queries.filter(status=SupportQuery.Status.REPLIED).count(),
            "resolved_queries": all_queries.filter(status=SupportQuery.Status.RESOLVED).count(),
            "selected_status": selected_status,
            "selected_category": selected_category,
            "search_q": search_q,
            "status_choices": SupportQuery.Status.choices,
            "category_choices": SupportQuery.Category.choices,
        },
    )


@role_required(User.Role.PLACEMENT_ADMIN)
@require_POST
def admin_support_reply_view(request, pk):
    query = get_object_or_404(SupportQuery, pk=pk)
    form = AdminSupportReplyForm(request.POST, instance=query)
    if form.is_valid():
        updated = form.save(commit=False)
        if updated.status == SupportQuery.Status.OPEN:
            updated.status = SupportQuery.Status.REPLIED
        updated.replied_by = request.user
        updated.replied_at = timezone.now()
        updated.save()
        messages.success(
            request,
            f"Reply sent to {query.student.full_name} (Roll No: {query.student.roll_no}).",
        )
    else:
        err_text = "; ".join(
            msg for errs in form.errors.values() for msg in errs
        ) or "Please provide a valid reply."
        messages.error(request, err_text)
    return redirect(_safe_next_url(request, "placements:admin_support_list"))


# ---------------------------------------------------------------------------
# College Management Module Views (Read-Only Oversight)
# ---------------------------------------------------------------------------


@role_required(User.Role.MANAGEMENT)
def management_dashboard(request):
    analytics = build_analytics_data()
    return render(
        request,
        "management/dashboard.html",
        {
            "kpis": analytics["kpis"],
            "branch_rows": analytics["branch_rows"],
            "course_rows": analytics["course_rows"],
            "chart_payload": analytics["chart_payload"],
        },
    )


@role_required(User.Role.MANAGEMENT)
def management_analytics_view(request):
    analytics = build_analytics_data()
    return render(
        request,
        "shared/analytics.html",
        {
            "kpis": analytics["kpis"],
            "branch_rows": analytics["branch_rows"],
            "course_rows": analytics["course_rows"],
            "chart_payload": analytics["chart_payload"],
        },
    )


@role_required(User.Role.MANAGEMENT)
def management_drives_list_view(request):
    today = timezone.localdate()
    scope = request.GET.get("scope", "all")
    category = request.GET.get("category", "")
    search_q = request.GET.get("q", "").strip()

    drives_qs = CompanyDrive.objects.annotate(
        applicant_count=Count("applications"),
        placed_count=Count(
            "applications",
            filter=Q(applications__status=Application.Status.PLACED),
        ),
    )

    if scope == "ongoing":
        drives_qs = drives_qs.filter(is_active=True, application_deadline__gte=today)
    if category in {CompanyCategory.MASS, CompanyCategory.CORE, CompanyCategory.DREAM}:
        drives_qs = drives_qs.filter(category=category)
    if search_q:
        drives_qs = drives_qs.filter(
            Q(company_name__icontains=search_q) | Q(job_role__icontains=search_q)
        )

    return render(
        request,
        "management/drives_list.html",
        {
            "drives": drives_qs,
            "scope": scope,
            "selected_category": category,
            "search_q": search_q,
            "categories": CompanyCategory.choices,
        },
    )


@role_required(User.Role.MANAGEMENT)
def management_drive_detail_view(request, pk):
    drive = get_object_or_404(CompanyDrive, pk=pk)
    applications = drive.applications.select_related("student__user").order_by(
        "student__roll_no"
    )
    return render(
        request,
        "shared/drive_detail.html",
        {
            "drive": drive,
            "applications": applications,
            "read_only": True,
        },
    )


@role_required(User.Role.MANAGEMENT)
def management_students_list_view(request):
    filter_form = StudentFilterForm(request.GET or None)
    students = filter_students_queryset(
        StudentProfile.objects.select_related("user").prefetch_related("applications__drive"),
        request.GET,
    )
    return render(
        request,
        "management/students_list.html",
        {"filter_form": filter_form, "students": students},
    )


@role_required(User.Role.MANAGEMENT)
def management_student_detail_view(request, pk):
    student = get_object_or_404(
        StudentProfile.objects.select_related("user"), pk=pk
    )
    applications = student.applications.select_related("drive").order_by("-applied_at")
    offcampus_records = student.offcampus_applications.all()

    return render(
        request,
        "management/student_detail.html",
        {
            "student": student,
            "applications": applications,
            "offcampus_records": offcampus_records,
        },
    )


@role_required(User.Role.MANAGEMENT)
def management_offcampus_list_view(request):
    params = request.GET.copy()
    if "status" not in request.GET:
        params["status"] = OffCampusApplication.Status.PLACED
    filter_form = OffCampusFilterForm(params)
    records = filter_offcampus_queryset(
        OffCampusApplication.objects.select_related("student__user"),
        params,
    )
    return render(
        request,
        "management/offcampus_list.html",
        {
            "filter_form": filter_form,
            "records": records,
            "showing_placed_default": "status" not in request.GET,
        },
    )
