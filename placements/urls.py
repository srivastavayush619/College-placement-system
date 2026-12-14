"""URL routing for the College Placement Management System."""

from django.urls import path

from . import views

app_name = "placements"

urlpatterns = [
    # Root & Authentication
    path("", views.home_view, name="home"),
    path("sw.js", views.service_worker_view, name="service_worker"),
    path("offline/", views.offline_view, name="offline"),
    path("healthz/", views.healthz_view, name="healthz"),
    path("robots.txt", views.robots_txt_view, name="robots_txt"),
    path("sitemap.xml", views.sitemap_xml_view, name="sitemap_xml"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register_student_view, name="register"),
    path("register-admin/", views.register_admin_view, name="register_admin"),
    path("account/profile/", views.account_profile_view, name="account_profile"),
    path("password-change/", views.password_change_view, name="password_change"),
    path("dashboard/", views.dashboard_redirect_view, name="dashboard_redirect"),
    path("policy/", views.policy_view, name="policy"),

    # Student Module
    path("student/dashboard/", views.student_dashboard, name="student_dashboard"),
    path("student/profile/", views.student_profile_view, name="student_profile"),
    path("student/drives/", views.student_drives_view, name="student_drives"),
    path("student/drives/<int:pk>/", views.student_drive_detail_view, name="student_drive_detail"),
    path("student/drives/<int:pk>/apply/", views.student_apply_drive_view, name="student_apply_drive"),
    path("student/applications/", views.student_applications_view, name="student_applications"),
    path("student/offcampus/", views.student_offcampus_view, name="student_offcampus"),
    path("student/offcampus/<int:pk>/edit/", views.student_offcampus_edit_view, name="student_offcampus_edit"),
    path("student/offcampus/<int:pk>/delete/", views.student_offcampus_delete_view, name="student_offcampus_delete"),
    path("student/support/", views.student_support_view, name="student_support"),

    # Placement Department Admin Module
    path("placement-admin/dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("placement-admin/analytics/", views.admin_analytics_view, name="admin_analytics"),
    path("placement-admin/drives/", views.admin_drives_list_view, name="admin_drives_list"),
    path("placement-admin/drives/create/", views.admin_drive_create_view, name="admin_drive_create"),
    path("placement-admin/drives/<int:pk>/", views.admin_drive_detail_view, name="admin_drive_detail"),
    path("placement-admin/drives/<int:pk>/edit/", views.admin_drive_update_view, name="admin_drive_update"),
    path("placement-admin/drives/<int:pk>/delete/", views.admin_drive_delete_view, name="admin_drive_delete"),
    path("placement-admin/students/", views.admin_students_list_view, name="admin_students_list"),
    path("placement-admin/students/create/", views.admin_student_create_view, name="admin_student_create"),
    path("placement-admin/students/export-csv/", views.admin_students_export_csv_view, name="admin_students_export_csv"),
    path("placement-admin/students/<int:pk>/", views.admin_student_detail_view, name="admin_student_detail"),
    path("placement-admin/students/<int:pk>/edit/", views.admin_student_update_view, name="admin_student_update"),
    path("placement-admin/students/<int:pk>/delete/", views.admin_student_delete_view, name="admin_student_delete"),
    path("placement-admin/admin-approvals/", views.admin_approvals_list_view, name="admin_approvals_list"),
    path("placement-admin/admin-approvals/<int:pk>/approve/", views.admin_approve_user_view, name="admin_approve_user"),
    path("placement-admin/admin-approvals/<int:pk>/reject/", views.admin_reject_user_view, name="admin_reject_user"),
    path("placement-admin/applications/", views.admin_applications_list_view, name="admin_applications_list"),
    path("placement-admin/applications/<int:pk>/update/", views.admin_application_update_view, name="admin_application_update"),
    path("placement-admin/offcampus/", views.admin_offcampus_list_view, name="admin_offcampus_list"),
    path("placement-admin/offcampus/<int:pk>/status/", views.admin_offcampus_update_status_view, name="admin_offcampus_update_status"),
    path("placement-admin/support/", views.admin_support_list_view, name="admin_support_list"),
    path("placement-admin/support/<int:pk>/reply/", views.admin_support_reply_view, name="admin_support_reply"),

    # College Management Module (Read-Only Oversight)
    path("management/dashboard/", views.management_dashboard, name="management_dashboard"),
    path("management/analytics/", views.management_analytics_view, name="management_analytics"),
    path("management/drives/", views.management_drives_list_view, name="management_drives_list"),
    path("management/drives/<int:pk>/", views.management_drive_detail_view, name="management_drive_detail"),
    path("management/students/", views.management_students_list_view, name="management_students_list"),
    path("management/students/<int:pk>/", views.management_student_detail_view, name="management_student_detail"),
    path("management/offcampus/", views.management_offcampus_list_view, name="management_offcampus_list"),
]
