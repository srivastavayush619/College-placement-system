"""Core placement business rules, filtering helpers, and analytics aggregations."""

from dataclasses import dataclass
from decimal import Decimal
from django.db import transaction
from django.db.models import Avg, Count, Max, Q
from django.utils import timezone

from .models import (
    BRANCH_CHOICES,
    CATEGORY_RANK,
    COURSE_CHOICES,
    Application,
    CompanyCategory,
    CompanyDrive,
    OffCampusApplication,
    StudentProfile,
)


class PlacementPolicyError(Exception):
    """Raised when a student cannot apply to a drive due to policy or criteria."""


@dataclass(frozen=True)
class DriveEligibilityResult:
    status_badge: str
    can_apply: bool
    reason: str
    badge_class: str
    is_closed: bool = False


def evaluate_student_drive_eligibility(
    student: StudentProfile,
    drive: CompanyDrive,
    existing_application: Application | None = None,
) -> DriveEligibilityResult:
    """
    Evaluate whether a student can apply to a specific on-campus drive.

    Priority order:
    1. Already Applied -> "Applied"
    2. Placement Policy (Max 2-Offer Cap & Dream > Core > Mass upgrade rule) -> "Blocked (Placement Policy)"
    3. Academic Eligibility Criteria (CGPA, Backlogs, Course, Branch) -> "Ineligible (Criteria)"
    4. Otherwise -> "Eligible" (with is_closed flag if drive is inactive or past deadline)
    """
    if existing_application is None:
        existing_application = Application.objects.filter(
            student=student, drive=drive
        ).first()

    if existing_application is not None:
        return DriveEligibilityResult(
            status_badge="Applied",
            can_apply=False,
            reason=f"Already applied (Current status: {existing_application.status}).",
            badge_class="primary",
            is_closed=not drive.is_ongoing,
        )

    # 1. Strict 2-Offer Cap
    if student.offer_count >= 2:
        return DriveEligibilityResult(
            status_badge="Blocked (Placement Policy)",
            can_apply=False,
            reason=(
                "Maximum 2-offer cap reached: you already hold 2 on-campus offers "
                "and cannot apply to further on-campus drives."
            ),
            badge_class="warning",
            is_closed=not drive.is_ongoing,
        )

    # 2. Category Upgrade Rule (Dream > Core > Mass)
    if student.offer_count == 1 and student.highest_placed_category:
        placed_rank = CATEGORY_RANK.get(student.highest_placed_category, 0)
        drive_rank = CATEGORY_RANK.get(drive.category, 0)
        if drive_rank < placed_rank:
            return DriveEligibilityResult(
                status_badge="Blocked (Placement Policy)",
                can_apply=False,
                reason=(
                    f"Category upgrade rule: you are already placed in a "
                    f"{student.highest_placed_category} company, so you cannot apply "
                    f"to {drive.category} category drives."
                ),
                badge_class="warning",
                is_closed=not drive.is_ongoing,
            )

    # 3. Academic Eligibility Check
    failures = []
    if student.cgpa < drive.min_cgpa:
        failures.append(f"CGPA {student.cgpa} is below required {drive.min_cgpa}")
    if student.active_backlogs > drive.max_backlogs:
        failures.append(
            f"Active backlogs ({student.active_backlogs}) exceed max allowed ({drive.max_backlogs})"
        )
    eligible_courses = drive.eligible_courses or []
    if eligible_courses and student.course not in eligible_courses:
        failures.append(
            f"Course {student.course} is not in eligible courses ({', '.join(eligible_courses)})"
        )
    eligible_branches = drive.eligible_branches or []
    if eligible_branches and student.branch not in eligible_branches:
        failures.append(
            f"Branch {student.branch} is not in eligible branches ({', '.join(eligible_branches)})"
        )

    if failures:
        return DriveEligibilityResult(
            status_badge="Ineligible (Criteria)",
            can_apply=False,
            reason="; ".join(failures) + ".",
            badge_class="danger",
            is_closed=not drive.is_ongoing,
        )

    # 4. Eligible (verify whether drive window is still open)
    if not drive.is_ongoing:
        return DriveEligibilityResult(
            status_badge="Eligible",
            can_apply=False,
            reason="You meet all criteria, but this drive's application window has closed.",
            badge_class="success",
            is_closed=True,
        )

    return DriveEligibilityResult(
        status_badge="Eligible",
        can_apply=True,
        reason="You meet all placement policies and academic eligibility criteria.",
        badge_class="success",
        is_closed=False,
    )


@transaction.atomic
def apply_to_drive(student: StudentProfile, drive: CompanyDrive) -> Application:
    """Safely validate rules under transaction lock and create an on-campus application."""
    locked_student = StudentProfile.objects.select_for_update().get(pk=student.pk)
    locked_student.recalculate_placement_status(save=True)

    result = evaluate_student_drive_eligibility(locked_student, drive)
    if not result.can_apply:
        raise PlacementPolicyError(result.reason)

    return Application.objects.create(
        student=locked_student,
        drive=drive,
        status=Application.Status.APPLIED,
    )


def filter_students_queryset(queryset, params):
    """Apply Course, Branch, Section, Username, and Placement Status filters."""
    course = (params.get("course") or "").strip()
    branch = (params.get("branch") or "").strip()
    section = (params.get("section") or "").strip().upper()
    username = (params.get("username") or "").strip()
    placement_status = (params.get("placement_status") or "").strip()

    if course:
        queryset = queryset.filter(course=course)
    if branch:
        queryset = queryset.filter(branch=branch)
    if section:
        queryset = queryset.filter(section__iexact=section)
    if username:
        queryset = queryset.filter(
            Q(user__username__icontains=username)
            | Q(user__first_name__icontains=username)
            | Q(user__last_name__icontains=username)
            | Q(roll_no__icontains=username)
        )

    if placement_status == "placed":
        queryset = queryset.filter(offer_count__gte=1)
    elif placement_status == "unplaced":
        queryset = queryset.filter(offer_count=0)
    elif placement_status == "1_offer":
        queryset = queryset.filter(offer_count=1)
    elif placement_status == "2_offers":
        queryset = queryset.filter(offer_count__gte=2)
    elif placement_status in {
        CompanyCategory.MASS,
        CompanyCategory.CORE,
        CompanyCategory.DREAM,
    }:
        queryset = queryset.filter(highest_placed_category=placement_status)

    return queryset


def filter_offcampus_queryset(queryset, params):
    """Apply Course, Branch, Section, Username, and Status filters to off-campus records."""
    course = (params.get("course") or "").strip()
    branch = (params.get("branch") or "").strip()
    section = (params.get("section") or "").strip().upper()
    username = (params.get("username") or "").strip()
    status = (params.get("status") or "").strip()

    if course:
        queryset = queryset.filter(student__course=course)
    if branch:
        queryset = queryset.filter(student__branch=branch)
    if section:
        queryset = queryset.filter(student__section__iexact=section)
    if username:
        queryset = queryset.filter(
            Q(student__user__username__icontains=username)
            | Q(student__user__first_name__icontains=username)
            | Q(student__user__last_name__icontains=username)
            | Q(student__roll_no__icontains=username)
            | Q(company_name__icontains=username)
        )
    if status:
        queryset = queryset.filter(status=status)

    return queryset


def build_analytics_data():
    """Aggregate campus placement metrics, branch-wise table, and Chart.js datasets."""
    students_qs = StudentProfile.objects.all()
    total_students = students_qs.count()
    placed_students = students_qs.filter(offer_count__gte=1).count()
    unplaced_students = total_students - placed_students
    one_offer_students = students_qs.filter(offer_count=1).count()
    two_offer_students = students_qs.filter(offer_count__gte=2).count()

    placed_apps = Application.objects.filter(status=Application.Status.PLACED).select_related(
        "drive", "student"
    )
    total_offers = placed_apps.count()

    package_stats = placed_apps.aggregate(
        highest=Max("drive__package_lpa"),
        average=Avg("drive__package_lpa"),
    )
    highest_package = package_stats["highest"] or Decimal("0.00")
    average_package = round(package_stats["average"] or Decimal("0.00"), 2)

    today = timezone.localdate()
    total_drives = CompanyDrive.objects.count()
    ongoing_drives = CompanyDrive.objects.filter(
        is_active=True, application_deadline__gte=today
    ).count()

    offcampus_placed_count = OffCampusApplication.objects.filter(
        status=OffCampusApplication.Status.PLACED
    ).count()

    placement_rate = (
        round((placed_students / total_students) * 100, 1) if total_students else 0.0
    )

    # Branch-wise statistics
    branch_labels_map = dict(BRANCH_CHOICES)
    branch_rows = []
    present_branches = set(students_qs.values_list("branch", flat=True).distinct())
    ordered_branches = [code for code, _ in BRANCH_CHOICES if code in present_branches]
    for extra in sorted(present_branches - set(ordered_branches)):
        ordered_branches.append(extra)

    for branch_code in ordered_branches:
        b_students = students_qs.filter(branch=branch_code)
        b_total = b_students.count()
        b_placed = b_students.filter(offer_count__gte=1).count()
        b_unplaced = b_total - b_placed
        b_apps = placed_apps.filter(student__branch=branch_code)
        b_offers = b_apps.count()
        b_mass = b_apps.filter(drive__category=CompanyCategory.MASS).count()
        b_core = b_apps.filter(drive__category=CompanyCategory.CORE).count()
        b_dream = b_apps.filter(drive__category=CompanyCategory.DREAM).count()
        b_rate = round((b_placed / b_total) * 100, 1) if b_total else 0.0
        branch_rows.append(
            {
                "branch": branch_code,
                "branch_name": branch_labels_map.get(branch_code, branch_code),
                "total": b_total,
                "placed": b_placed,
                "unplaced": b_unplaced,
                "placement_rate": b_rate,
                "total_offers": b_offers,
                "mass_offers": b_mass,
                "core_offers": b_core,
                "dream_offers": b_dream,
            }
        )

    # Category-wise offers & drives
    categories = [CompanyCategory.MASS, CompanyCategory.CORE, CompanyCategory.DREAM]
    category_offer_counts = [
        placed_apps.filter(drive__category=cat).count() for cat in categories
    ]
    category_drive_counts = [
        CompanyDrive.objects.filter(category=cat).count() for cat in categories
    ]

    # Company-wise placed counts (top 10 companies with drives/offers)
    company_stats = (
        CompanyDrive.objects.annotate(
            placed_count=Count(
                "applications",
                filter=Q(applications__status=Application.Status.PLACED),
            ),
            applicant_count=Count("applications"),
        )
        .order_by("-placed_count", "-applicant_count", "company_name")[:10]
    )

    company_labels = [f"{d.company_name} ({d.category})" for d in company_stats]
    company_placed_counts = [d.placed_count for d in company_stats]
    company_categories = [d.category for d in company_stats]

    chart_payload = {
        "placed_vs_unplaced": {
            "labels": ["Placed Students", "Unplaced Students"],
            "data": [placed_students, unplaced_students],
        },
        "jobs_offered": {
            "labels": ["0 Offers (Unplaced)", "1 Offer", "2 Offers (Max Cap)"],
            "data": [unplaced_students, one_offer_students, two_offer_students],
        },
        "category_breakdown": {
            "labels": categories,
            "offers": category_offer_counts,
            "drives": category_drive_counts,
        },
        "company_breakdown": {
            "labels": company_labels,
            "placed": company_placed_counts,
            "categories": company_categories,
        },
        "branch_breakdown": {
            "labels": [row["branch"] for row in branch_rows],
            "placed": [row["placed"] for row in branch_rows],
            "unplaced": [row["unplaced"] for row in branch_rows],
        },
    }

    # Course-wise statistics across the campus
    course_labels_map = dict(COURSE_CHOICES)
    course_rows = []
    present_courses = set(students_qs.values_list("course", flat=True).distinct())
    ordered_courses = [code for code, _ in COURSE_CHOICES if code in present_courses]
    for extra in sorted(present_courses - set(ordered_courses)):
        ordered_courses.append(extra)

    for course_code in ordered_courses:
        c_students = students_qs.filter(course=course_code)
        c_total = c_students.count()
        c_placed = c_students.filter(offer_count__gte=1).count()
        c_offers = placed_apps.filter(student__course=course_code).count()
        c_rate = round((c_placed / c_total) * 100, 1) if c_total else 0.0
        course_rows.append(
            {
                "course": course_code,
                "course_name": course_labels_map.get(course_code, course_code),
                "total": c_total,
                "placed": c_placed,
                "unplaced": c_total - c_placed,
                "placement_rate": c_rate,
                "total_offers": c_offers,
            }
        )

    return {
        "kpis": {
            "total_students": total_students,
            "placed_students": placed_students,
            "unplaced_students": unplaced_students,
            "placement_rate": placement_rate,
            "total_offers": total_offers,
            "total_drives": total_drives,
            "ongoing_drives": ongoing_drives,
            "offcampus_placed_count": offcampus_placed_count,
            "highest_package": highest_package,
            "average_package": average_package,
        },
        "branch_rows": branch_rows,
        "course_rows": course_rows,
        "chart_payload": chart_payload,
    }
