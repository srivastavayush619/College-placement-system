"""Django REST Framework API views for the F-HIRE Flutter mobile app."""

import csv
from django.contrib.auth import authenticate
from django.core.cache import cache
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, parsers, status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .api_permissions import (
    IsAdminOrManagementRole,
    IsManagementRole,
    IsPlacementAdminRole,
    IsStudentRole,
)
from .api_serializers import (
    ApplicationSerializer,
    CompanyDriveSerializer,
    OffCampusApplicationSerializer,
    PasswordChangeAPISerializer,
    StudentProfileSerializer,
    StudentRegisterAPISerializer,
    SupportQuerySerializer,
    UserSummarySerializer,
)
from .models import (
    BRANCH_CHOICES,
    COURSE_CHOICES,
    SECTION_CHOICES,
    Application,
    CompanyCategory,
    CompanyDrive,
    OffCampusApplication,
    StudentProfile,
    SupportQuery,
)
from .services import (
    PlacementPolicyError,
    apply_to_drive,
    build_analytics_data,
    evaluate_student_drive_eligibility,
    filter_offcampus_queryset,
    filter_students_queryset,
)
from .views import _csv_safe, _get_student_profile_or_403, _login_rate_limit_key, protected_media_view


def _issue_jwt_payload(user, request):
    refresh = RefreshToken.for_user(user)
    payload = {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "user": UserSummarySerializer(user, context={"request": request}).data,
    }
    if user.is_student:
        profile = _get_student_profile_or_403(user)
        payload["student_profile"] = StudentProfileSerializer(
            profile, context={"request": request}
        ).data
    return payload


# ---------------------------------------------------------------------------
# Auth & Metadata Endpoints
# ---------------------------------------------------------------------------


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = (request.data.get("username") or "").strip()
        password = request.data.get("password") or ""

        rl_key = _login_rate_limit_key(request, username)
        failures = cache.get(rl_key, 0)
        if failures >= 8:
            return Response(
                {"detail": "Too many failed login attempts. Wait 5 minutes and try again."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        user = authenticate(request=request, username=username, password=password)
        if user is None or not user.is_active:
            cache.set(rl_key, failures + 1, timeout=300)
            return Response(
                {"detail": "Invalid roll number / username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if user.is_placement_admin and not (user.is_approved or user.is_main_admin or user.is_superuser):
            return Response(
                {"detail": "Your admin account is pending approval from the Main Placement Admin."},
                status=status.HTTP_403_FORBIDDEN,
            )

        cache.delete(rl_key)
        return Response(_issue_jwt_payload(user, request), status=status.HTTP_200_OK)


class StudentRegisterAPIView(APIView):
    permission_classes = [AllowAny]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]

    def post(self, request):
        serializer = StudentRegisterAPISerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(_issue_jwt_payload(user, request), status=status.HTTP_201_CREATED)


class CurrentUserAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = {"user": UserSummarySerializer(request.user, context={"request": request}).data}
        if request.user.is_student:
            profile = _get_student_profile_or_403(request.user)
            data["student_profile"] = StudentProfileSerializer(
                profile, context={"request": request}
            ).data
        return Response(data)

    def patch(self, request):
        serializer = UserSummarySerializer(
            request.user,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return self.get(request)


class PasswordChangeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PasswordChangeAPISerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return Response({"detail": "Password updated successfully."})


class MetadataChoicesAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {
                "courses": [{"code": k, "label": v} for k, v in COURSE_CHOICES],
                "branches": [{"code": k, "label": v} for k, v in BRANCH_CHOICES],
                "sections": [{"code": k, "label": v} for k, v in SECTION_CHOICES],
                "categories": [{"code": k, "label": v} for k, v in CompanyCategory.choices],
                "application_statuses": [
                    {"code": k, "label": v} for k, v in Application.Status.choices
                ],
                "policy": {
                    "hierarchy": ["Dream", "Core", "Mass"],
                    "max_offers": 2,
                    "rules": [
                        "Academic Criteria: CGPA >= min_cgpa, active backlogs <= max_backlogs, and matching course/branch.",
                        "Maximum 2-Offer Cap: Students with 2 on-campus offers are blocked from further on-campus drives.",
                        "Dream > Core > Mass Upgrade Rule: Placed in Dream blocks Core & Mass; placed in Core blocks Mass; placed in Mass allows Mass, Core, or Dream until 2 offers.",
                        "Off-Campus Tracker: Personal off-campus offers are tracked separately and do not count toward the 2-offer on-campus cap.",
                    ],
                },
            }
        )


class ProtectedFileAPIView(APIView):
    """JWT-authenticated proxy to protected_media_view for mobile PDF downloads."""

    permission_classes = [IsAuthenticated]

    def get(self, request, file_path):
        return protected_media_view(request, file_path)


# ---------------------------------------------------------------------------
# Student API Endpoints
# ---------------------------------------------------------------------------


def _serialize_drive_for_student(student, drive, existing_app, request):
    eligibility = evaluate_student_drive_eligibility(student, drive, existing_app)
    data = CompanyDriveSerializer(drive, context={"request": request}).data
    data["eligibility"] = {
        "status_badge": eligibility.status_badge,
        "can_apply": eligibility.can_apply,
        "reason": eligibility.reason,
        "is_closed": eligibility.is_closed,
    }
    data["my_application"] = (
        ApplicationSerializer(existing_app, context={"request": request}).data
        if existing_app
        else None
    )
    return data


class StudentDashboardAPIView(APIView):
    permission_classes = [IsStudentRole]

    def get(self, request):
        student = _get_student_profile_or_403(request.user)
        today = timezone.localdate()
        ongoing_drives = CompanyDrive.objects.filter(
            is_active=True, application_deadline__gte=today
        ).order_by("application_deadline", "-drive_date")

        app_map = {
            app.drive_id: app
            for app in Application.objects.filter(student=student).select_related("drive")
        }

        drives_payload = []
        eligible_count = 0
        for drive in ongoing_drives:
            existing_app = app_map.get(drive.id)
            serialized = _serialize_drive_for_student(student, drive, existing_app, request)
            if serialized["eligibility"]["can_apply"]:
                eligible_count += 1
            drives_payload.append(serialized)

        recent_apps = student.applications.select_related("drive")[:5]
        return Response(
            {
                "profile": StudentProfileSerializer(student, context={"request": request}).data,
                "stats": {
                    "ongoing_drives": ongoing_drives.count(),
                    "eligible_drives": eligible_count,
                    "oncampus_applications": len(app_map),
                    "offcampus_applications": student.offcampus_applications.count(),
                },
                "ongoing_drives": drives_payload[:8],
                "recent_applications": ApplicationSerializer(
                    recent_apps, many=True, context={"request": request}
                ).data,
            }
        )


class StudentProfileAPIView(APIView):
    permission_classes = [IsStudentRole]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]

    def get(self, request):
        student = _get_student_profile_or_403(request.user)
        return Response(StudentProfileSerializer(student, context={"request": request}).data)

    def patch(self, request):
        student = _get_student_profile_or_403(request.user)
        serializer = StudentProfileSerializer(
            student, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class StudentDrivesListAPIView(APIView):
    permission_classes = [IsStudentRole]

    def get(self, request):
        student = _get_student_profile_or_403(request.user)
        today = timezone.localdate()
        scope = request.query_params.get("scope", "ongoing")
        category = request.query_params.get("category", "")
        search_q = request.query_params.get("q", "").strip()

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
        results = [
            _serialize_drive_for_student(student, drive, app_map.get(drive.id), request)
            for drive in drives_qs
        ]
        return Response(results)


class StudentDriveDetailAPIView(APIView):
    permission_classes = [IsStudentRole]

    def get(self, request, pk):
        student = _get_student_profile_or_403(request.user)
        drive = get_object_or_404(CompanyDrive, pk=pk)
        existing_app = Application.objects.filter(student=student, drive=drive).first()
        return Response(_serialize_drive_for_student(student, drive, existing_app, request))


class StudentApplyDriveAPIView(APIView):
    permission_classes = [IsStudentRole]

    def post(self, request, pk):
        student = _get_student_profile_or_403(request.user)
        drive = get_object_or_404(CompanyDrive, pk=pk)
        try:
            application = apply_to_drive(student, drive)
        except PlacementPolicyError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "detail": f"Successfully applied to {drive.company_name} ({drive.job_role}).",
                "application": ApplicationSerializer(
                    application, context={"request": request}
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


class StudentApplicationsListAPIView(generics.ListAPIView):
    permission_classes = [IsStudentRole]
    serializer_class = ApplicationSerializer

    def get_queryset(self):
        student = _get_student_profile_or_403(self.request.user)
        return student.applications.select_related("drive", "student__user").order_by("-applied_at")


class StudentOffCampusListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsStudentRole]
    serializer_class = OffCampusApplicationSerializer
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]

    def get_queryset(self):
        student = _get_student_profile_or_403(self.request.user)
        return student.offcampus_applications.select_related("student__user").all()

    def perform_create(self, serializer):
        student = _get_student_profile_or_403(self.request.user)
        serializer.save(student=student)


class StudentOffCampusDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsStudentRole]
    serializer_class = OffCampusApplicationSerializer
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]

    def get_queryset(self):
        student = _get_student_profile_or_403(self.request.user)
        return student.offcampus_applications.select_related("student__user").all()


# ---------------------------------------------------------------------------
# Placement Department Admin & College Management API Endpoints
# ---------------------------------------------------------------------------


class AnalyticsAPIView(APIView):
    permission_classes = [IsAdminOrManagementRole]

    def get(self, request):
        data = build_analytics_data()
        kpis = dict(data["kpis"])
        kpis["highest_package"] = str(kpis["highest_package"])
        kpis["average_package"] = str(kpis["average_package"])
        return Response(
            {
                "kpis": kpis,
                "branch_rows": data["branch_rows"],
                "course_rows": data["course_rows"],
                "chart_payload": data["chart_payload"],
            }
        )


def _filter_drives(request):
    today = timezone.localdate()
    scope = request.query_params.get("scope", "all")
    category = request.query_params.get("category", "")
    search_q = request.query_params.get("q", "").strip()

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
    return drives_qs


class AdminDrivesListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsPlacementAdminRole]
    serializer_class = CompanyDriveSerializer

    def get_queryset(self):
        return _filter_drives(self.request)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class AdminDriveDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsPlacementAdminRole]
    serializer_class = CompanyDriveSerializer
    queryset = CompanyDrive.objects.annotate(
        applicant_count=Count("applications"),
        placed_count=Count(
            "applications",
            filter=Q(applications__status=Application.Status.PLACED),
        ),
    )

    def retrieve(self, request, *args, **kwargs):
        drive = self.get_object()
        drive_data = self.get_serializer(drive).data
        apps = drive.applications.select_related("student__user").order_by("student__roll_no")
        drive_data["applications"] = ApplicationSerializer(
            apps, many=True, context={"request": request}
        ).data
        return Response(drive_data)


class AdminStudentsListAPIView(generics.ListAPIView):
    permission_classes = [IsPlacementAdminRole]
    serializer_class = StudentProfileSerializer

    def get_queryset(self):
        return filter_students_queryset(
            StudentProfile.objects.select_related("user").prefetch_related("applications__drive"),
            self.request.query_params,
        )


class AdminStudentsExportCSVAPIView(APIView):
    permission_classes = [IsPlacementAdminRole]

    def get(self, request):
        students = filter_students_queryset(
            StudentProfile.objects.select_related("user").prefetch_related("applications__drive"),
            request.query_params,
        )
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="fhire_students_placements.csv"'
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
            placed = [
                f"{a.drive.company_name} ({a.drive.category} - {a.drive.package_lpa} LPA)"
                for a in s.applications.all()
                if a.status == Application.Status.PLACED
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
                    _csv_safe("; ".join(placed) if placed else "None"),
                ]
            )
        return response


def _student_detail_payload(student, request):
    apps = student.applications.select_related("drive", "student__user").order_by("-applied_at")
    offcampus = student.offcampus_applications.select_related("student__user").all()
    return {
        "profile": StudentProfileSerializer(student, context={"request": request}).data,
        "applications": ApplicationSerializer(apps, many=True, context={"request": request}).data,
        "offcampus_records": OffCampusApplicationSerializer(
            offcampus, many=True, context={"request": request}
        ).data,
    }


class AdminStudentDetailAPIView(APIView):
    permission_classes = [IsPlacementAdminRole]

    def get(self, request, pk):
        student = get_object_or_404(StudentProfile.objects.select_related("user"), pk=pk)
        return Response(_student_detail_payload(student, request))


class AdminApplicationsListAPIView(generics.ListAPIView):
    permission_classes = [IsPlacementAdminRole]
    serializer_class = ApplicationSerializer

    def get_queryset(self):
        qs = Application.objects.select_related("student__user", "drive")
        drive_id = (self.request.query_params.get("drive") or "").strip()
        app_status = (self.request.query_params.get("status") or "").strip()
        branch = (self.request.query_params.get("branch") or "").strip()
        search_q = (self.request.query_params.get("q") or "").strip()

        if drive_id.isdigit():
            qs = qs.filter(drive_id=int(drive_id))
        if app_status:
            qs = qs.filter(status=app_status)
        if branch:
            qs = qs.filter(student__branch=branch)
        if search_q:
            qs = qs.filter(
                Q(student__user__username__icontains=search_q)
                | Q(student__roll_no__icontains=search_q)
                | Q(drive__company_name__icontains=search_q)
            )
        return qs


class AdminApplicationUpdateAPIView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsPlacementAdminRole]
    serializer_class = ApplicationSerializer
    queryset = Application.objects.select_related("student__user", "drive")
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]

    def perform_update(self, serializer):
        updated = serializer.save()
        updated.student.recalculate_placement_status(save=True)


class AdminOffCampusListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsPlacementAdminRole]
    serializer_class = OffCampusApplicationSerializer
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]

    def get_queryset(self):
        return filter_offcampus_queryset(
            OffCampusApplication.objects.select_related("student__user"),
            self.request.query_params,
        )

    def perform_create(self, serializer):
        if "student" not in serializer.validated_data:
            raise DRFValidationError({"student": ["Student is required."]})
        serializer.save()


class AdminOffCampusDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsPlacementAdminRole]
    serializer_class = OffCampusApplicationSerializer
    queryset = OffCampusApplication.objects.select_related("student__user")
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]


# ---------------------------------------------------------------------------
# College Management (Read-Only Oversight) API Endpoints
# ---------------------------------------------------------------------------


class ManagementDrivesListAPIView(generics.ListAPIView):
    permission_classes = [IsManagementRole]
    serializer_class = CompanyDriveSerializer

    def get_queryset(self):
        return _filter_drives(self.request)


class ManagementDriveDetailAPIView(APIView):
    permission_classes = [IsManagementRole]

    def get(self, request, pk):
        drive = get_object_or_404(
            CompanyDrive.objects.annotate(
                applicant_count=Count("applications"),
                placed_count=Count(
                    "applications",
                    filter=Q(applications__status=Application.Status.PLACED),
                ),
            ),
            pk=pk,
        )
        data = CompanyDriveSerializer(drive, context={"request": request}).data
        apps = drive.applications.select_related("student__user").order_by("student__roll_no")
        data["applications"] = ApplicationSerializer(
            apps, many=True, context={"request": request}
        ).data
        return Response(data)


class ManagementStudentsListAPIView(generics.ListAPIView):
    permission_classes = [IsManagementRole]
    serializer_class = StudentProfileSerializer

    def get_queryset(self):
        return filter_students_queryset(
            StudentProfile.objects.select_related("user").prefetch_related("applications__drive"),
            self.request.query_params,
        )


class ManagementStudentDetailAPIView(APIView):
    permission_classes = [IsManagementRole]

    def get(self, request, pk):
        student = get_object_or_404(StudentProfile.objects.select_related("user"), pk=pk)
        return Response(_student_detail_payload(student, request))


class ManagementOffCampusListAPIView(generics.ListAPIView):
    permission_classes = [IsManagementRole]
    serializer_class = OffCampusApplicationSerializer

    def get_queryset(self):
        params = self.request.query_params.copy()
        if "status" not in self.request.query_params:
            params["status"] = OffCampusApplication.Status.PLACED
        return filter_offcampus_queryset(
            OffCampusApplication.objects.select_related("student__user"),
            params,
        )


class StudentSupportListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsStudentRole]
    serializer_class = SupportQuerySerializer

    def get_queryset(self):
        student = _get_student_profile_or_403(self.request.user)
        return SupportQuery.objects.filter(student=student).select_related("student__user", "replied_by")

    def perform_create(self, serializer):
        student = _get_student_profile_or_403(self.request.user)
        serializer.save(student=student, status=SupportQuery.Status.OPEN)


class AdminSupportListAPIView(generics.ListAPIView):
    permission_classes = [IsPlacementAdminRole]
    serializer_class = SupportQuerySerializer

    def get_queryset(self):
        qs = SupportQuery.objects.select_related("student__user", "replied_by")
        status_filter = self.request.query_params.get("status", "").strip()
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs


class AdminSupportReplyAPIView(APIView):
    permission_classes = [IsPlacementAdminRole]

    def patch(self, request, pk):
        query = get_object_or_404(SupportQuery, pk=pk)
        reply_text = (request.data.get("admin_reply") or "").strip()
        new_status = (request.data.get("status") or SupportQuery.Status.REPLIED).strip()
        if not reply_text:
            raise DRFValidationError({"admin_reply": ["Reply message cannot be empty."]})
        if new_status not in {SupportQuery.Status.REPLIED, SupportQuery.Status.RESOLVED}:
            new_status = SupportQuery.Status.REPLIED
        query.admin_reply = reply_text
        query.status = new_status
        query.replied_by = request.user
        query.replied_at = timezone.now()
        query.save()
        return Response(SupportQuerySerializer(query, context={"request": request}).data)
