"""REST API v1 URL routing for the F-HIRE Flutter mobile app."""

from django.urls import path, re_path
from rest_framework_simplejwt.views import TokenRefreshView

from . import api_views

urlpatterns = [
    # Auth & Metadata
    path("auth/login/", api_views.LoginAPIView.as_view(), name="api_login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="api_token_refresh"),
    path("auth/register/", api_views.StudentRegisterAPIView.as_view(), name="api_register"),
    path("auth/me/", api_views.CurrentUserAPIView.as_view(), name="api_me"),
    path("auth/password-change/", api_views.PasswordChangeAPIView.as_view(), name="api_password_change"),
    path("meta/choices/", api_views.MetadataChoicesAPIView.as_view(), name="api_meta_choices"),
    re_path(r"^files/(?P<file_path>.+)$", api_views.ProtectedFileAPIView.as_view(), name="api_protected_file"),

    # Student API
    path("student/dashboard/", api_views.StudentDashboardAPIView.as_view(), name="api_student_dashboard"),
    path("student/profile/", api_views.StudentProfileAPIView.as_view(), name="api_student_profile"),
    path("student/drives/", api_views.StudentDrivesListAPIView.as_view(), name="api_student_drives"),
    path("student/drives/<int:pk>/", api_views.StudentDriveDetailAPIView.as_view(), name="api_student_drive_detail"),
    path("student/drives/<int:pk>/apply/", api_views.StudentApplyDriveAPIView.as_view(), name="api_student_apply_drive"),
    path("student/applications/", api_views.StudentApplicationsListAPIView.as_view(), name="api_student_applications"),
    path("student/offcampus/", api_views.StudentOffCampusListCreateAPIView.as_view(), name="api_student_offcampus"),
    path("student/offcampus/<int:pk>/", api_views.StudentOffCampusDetailAPIView.as_view(), name="api_student_offcampus_detail"),
    path("student/support/", api_views.StudentSupportListCreateAPIView.as_view(), name="api_student_support"),

    # Placement Admin API
    path("admin/analytics/", api_views.AnalyticsAPIView.as_view(), name="api_admin_analytics"),
    path("admin/drives/", api_views.AdminDrivesListCreateAPIView.as_view(), name="api_admin_drives"),
    path("admin/drives/<int:pk>/", api_views.AdminDriveDetailAPIView.as_view(), name="api_admin_drive_detail"),
    path("admin/students/", api_views.AdminStudentsListAPIView.as_view(), name="api_admin_students"),
    path("admin/students/export-csv/", api_views.AdminStudentsExportCSVAPIView.as_view(), name="api_admin_students_export_csv"),
    path("admin/students/<int:pk>/", api_views.AdminStudentDetailAPIView.as_view(), name="api_admin_student_detail"),
    path("admin/applications/", api_views.AdminApplicationsListAPIView.as_view(), name="api_admin_applications"),
    path("admin/applications/<int:pk>/", api_views.AdminApplicationUpdateAPIView.as_view(), name="api_admin_application_update"),
    path("admin/offcampus/", api_views.AdminOffCampusListCreateAPIView.as_view(), name="api_admin_offcampus"),
    path("admin/offcampus/<int:pk>/", api_views.AdminOffCampusDetailAPIView.as_view(), name="api_admin_offcampus_detail"),
    path("admin/support/", api_views.AdminSupportListAPIView.as_view(), name="api_admin_support"),
    path("admin/support/<int:pk>/reply/", api_views.AdminSupportReplyAPIView.as_view(), name="api_admin_support_reply"),

    # College Management API (Read-Only)
    path("management/analytics/", api_views.AnalyticsAPIView.as_view(), name="api_management_analytics"),
    path("management/drives/", api_views.ManagementDrivesListAPIView.as_view(), name="api_management_drives"),
    path("management/drives/<int:pk>/", api_views.ManagementDriveDetailAPIView.as_view(), name="api_management_drive_detail"),
    path("management/students/", api_views.ManagementStudentsListAPIView.as_view(), name="api_management_students"),
    path("management/students/<int:pk>/", api_views.ManagementStudentDetailAPIView.as_view(), name="api_management_student_detail"),
    path("management/offcampus/", api_views.ManagementOffCampusListAPIView.as_view(), name="api_management_offcampus"),
]
