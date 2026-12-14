"""Automated test suite for RBAC, Placement Rules (Dream > Core > Mass), and Portal Workflows."""

import shutil
import tempfile
from datetime import timedelta
from decimal import Decimal
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import (
    Application,
    CompanyCategory,
    CompanyDrive,
    OffCampusApplication,
    StudentProfile,
    SupportQuery,
    User,
    validate_pdf_file,
)
from .services import (
    PlacementPolicyError,
    apply_to_drive,
    build_analytics_data,
    evaluate_student_drive_eligibility,
)


class PlacementSystemTestBase(TestCase):
    def setUp(self):
        self.today = timezone.localdate()

        self.admin_user = User.objects.create_user(
            username="admin_user",
            email="admin@college.edu",
            password="Password@123",
            role=User.Role.PLACEMENT_ADMIN,
            staff_id="STAFF100",
            is_approved=True,
            is_main_admin=True,
        )
        self.mgmt_user = User.objects.create_user(
            username="mgmt_user",
            email="mgmt@college.edu",
            password="Password@123",
            role=User.Role.MANAGEMENT,
            is_approved=True,
        )

        self.student_user = User.objects.create_user(
            username="21010101",
            first_name="Kiran",
            last_name="Kumar",
            email="kiran@student.edu",
            password="Password@123",
            role=User.Role.STUDENT,
            is_approved=True,
        )
        self.student = StudentProfile.objects.create(
            user=self.student_user,
            roll_no="21010101",
            course="B.Tech",
            branch="CSE",
            section="A",
            cgpa=Decimal("8.50"),
            active_backlogs=0,
            phone="9998887776",
        )

        self.mass_drive = CompanyDrive.objects.create(
            company_name="MassCorp",
            job_role="Graduate Trainee",
            job_description="Mass recruitment role",
            package_lpa=Decimal("4.00"),
            category=CompanyCategory.MASS,
            min_cgpa=Decimal("6.00"),
            max_backlogs=1,
            eligible_courses=["B.Tech"],
            eligible_branches=["CSE", "IT", "ECE"],
            drive_date=self.today + timedelta(days=10),
            application_deadline=self.today + timedelta(days=5),
            is_active=True,
        )
        self.core_drive = CompanyDrive.objects.create(
            company_name="CoreTech",
            job_role="Systems Developer",
            job_description="Core tech role",
            package_lpa=Decimal("8.50"),
            category=CompanyCategory.CORE,
            min_cgpa=Decimal("7.50"),
            max_backlogs=0,
            eligible_courses=["B.Tech"],
            eligible_branches=["CSE", "IT"],
            drive_date=self.today + timedelta(days=12),
            application_deadline=self.today + timedelta(days=6),
            is_active=True,
        )
        self.dream_drive = CompanyDrive.objects.create(
            company_name="DreamSoft",
            job_role="SDE-1",
            job_description="Dream product role",
            package_lpa=Decimal("22.00"),
            category=CompanyCategory.DREAM,
            min_cgpa=Decimal("8.00"),
            max_backlogs=0,
            eligible_courses=["B.Tech"],
            eligible_branches=["CSE", "IT"],
            drive_date=self.today + timedelta(days=15),
            application_deadline=self.today + timedelta(days=7),
            is_active=True,
        )
        self.dream_drive_2 = CompanyDrive.objects.create(
            company_name="DreamCloud",
            job_role="Cloud SDE",
            job_description="Second dream role",
            package_lpa=Decimal("25.00"),
            category=CompanyCategory.DREAM,
            min_cgpa=Decimal("8.00"),
            max_backlogs=0,
            eligible_courses=["B.Tech"],
            eligible_branches=["CSE"],
            drive_date=self.today + timedelta(days=18),
            application_deadline=self.today + timedelta(days=8),
            is_active=True,
        )


class PlacementPolicyRulesTests(PlacementSystemTestBase):
    def test_academic_eligibility_criteria_blocks_ineligible_students(self):
        # Low CGPA
        self.student.cgpa = Decimal("7.00")
        self.student.save()
        res = evaluate_student_drive_eligibility(self.student, self.core_drive)
        self.assertEqual(res.status_badge, "Ineligible (Criteria)")
        self.assertFalse(res.can_apply)

        # Too many backlogs
        self.student.cgpa = Decimal("8.50")
        self.student.active_backlogs = 1
        self.student.save()
        res = evaluate_student_drive_eligibility(self.student, self.core_drive)
        self.assertEqual(res.status_badge, "Ineligible (Criteria)")
        self.assertFalse(res.can_apply)

        # Ineligible branch
        self.student.active_backlogs = 0
        self.student.branch = "ME"
        self.student.save()
        res = evaluate_student_drive_eligibility(self.student, self.core_drive)
        self.assertEqual(res.status_badge, "Ineligible (Criteria)")

        # Ineligible course
        self.student.branch = "CSE"
        self.student.course = "MCA"
        self.student.save()
        res = evaluate_student_drive_eligibility(self.student, self.core_drive)
        self.assertEqual(res.status_badge, "Ineligible (Criteria)")

    def test_placed_in_mass_can_apply_to_core_and_dream(self):
        app = apply_to_drive(self.student, self.mass_drive)
        self.assertEqual(
            evaluate_student_drive_eligibility(self.student, self.mass_drive).status_badge,
            "Applied",
        )
        app.status = Application.Status.PLACED
        app.save()
        self.student.refresh_from_db()
        self.assertEqual(self.student.offer_count, 1)
        self.assertEqual(self.student.highest_placed_category, CompanyCategory.MASS)

        self.assertTrue(
            evaluate_student_drive_eligibility(self.student, self.core_drive).can_apply
        )
        self.assertTrue(
            evaluate_student_drive_eligibility(self.student, self.dream_drive).can_apply
        )

    def test_placed_in_core_blocked_from_mass_allowed_core_and_dream(self):
        app = apply_to_drive(self.student, self.core_drive)
        app.status = Application.Status.PLACED
        app.save()
        self.student.refresh_from_db()
        self.assertEqual(self.student.highest_placed_category, CompanyCategory.CORE)

        mass_res = evaluate_student_drive_eligibility(self.student, self.mass_drive)
        self.assertEqual(mass_res.status_badge, "Blocked (Placement Policy)")
        self.assertFalse(mass_res.can_apply)
        with self.assertRaises(PlacementPolicyError):
            apply_to_drive(self.student, self.mass_drive)

        dream_res = evaluate_student_drive_eligibility(self.student, self.dream_drive)
        self.assertEqual(dream_res.status_badge, "Eligible")
        self.assertTrue(dream_res.can_apply)

    def test_placed_in_dream_blocked_from_core_and_mass(self):
        app = apply_to_drive(self.student, self.dream_drive)
        app.status = Application.Status.PLACED
        app.save()
        self.student.refresh_from_db()

        for lower_drive in (self.mass_drive, self.core_drive):
            res = evaluate_student_drive_eligibility(self.student, lower_drive)
            self.assertEqual(res.status_badge, "Blocked (Placement Policy)")
            self.assertFalse(res.can_apply)

        # Second Dream drive is still allowed until 2-offer cap
        res_dream2 = evaluate_student_drive_eligibility(self.student, self.dream_drive_2)
        self.assertEqual(res_dream2.status_badge, "Eligible")
        self.assertTrue(res_dream2.can_apply)

    def test_max_two_offer_cap_blocks_all_further_drives(self):
        app1 = apply_to_drive(self.student, self.mass_drive)
        app1.status = Application.Status.PLACED
        app1.save()

        app2 = apply_to_drive(self.student, self.core_drive)
        app2.status = Application.Status.PLACED
        app2.save()

        self.student.refresh_from_db()
        self.assertEqual(self.student.offer_count, 2)
        self.assertEqual(self.student.highest_placed_category, CompanyCategory.CORE)

        # Even Dream drive is blocked once 2 offers are reached
        dream_res = evaluate_student_drive_eligibility(self.student, self.dream_drive)
        self.assertEqual(dream_res.status_badge, "Blocked (Placement Policy)")
        self.assertFalse(dream_res.can_apply)
        with self.assertRaises(PlacementPolicyError):
            apply_to_drive(self.student, self.dream_drive)


class RBACAndWorkflowTests(PlacementSystemTestBase):
    def test_role_based_dashboard_redirection_and_access_restrictions(self):
        # Student login -> student dashboard
        self.client.login(username="21010101", password="Password@123")
        resp = self.client.get(reverse("placements:dashboard_redirect"))
        self.assertRedirects(resp, reverse("placements:student_dashboard"))

        # Student blocked from Admin & Management endpoints
        self.assertEqual(
            self.client.get(reverse("placements:admin_dashboard")).status_code, 403
        )
        self.assertEqual(
            self.client.get(reverse("placements:management_dashboard")).status_code, 403
        )

        # Placement Admin login -> admin dashboard, blocked from student & management
        self.client.login(username="admin_user", password="Password@123")
        resp = self.client.get(reverse("placements:dashboard_redirect"))
        self.assertRedirects(resp, reverse("placements:admin_dashboard"))
        self.assertEqual(
            self.client.get(reverse("placements:student_dashboard")).status_code, 403
        )

        # College Management login -> management dashboard, blocked from admin CRUD
        self.client.login(username="mgmt_user", password="Password@123")
        resp = self.client.get(reverse("placements:dashboard_redirect"))
        self.assertRedirects(resp, reverse("placements:management_dashboard"))
        self.assertEqual(
            self.client.get(reverse("placements:admin_drive_create")).status_code, 403
        )

    def test_student_registration_with_resume_pdf(self):
        resume = SimpleUploadedFile(
            "resume.pdf", b"%PDF-1.4 fake pdf content", content_type="application/pdf"
        )
        resp = self.client.post(
            reverse("placements:register"),
            {
                "first_name": "Meera",
                "last_name": "Joshi",
                "email": "meera@student.edu",
                "password1": "ComplexPass@2026",
                "password2": "ComplexPass@2026",
                "roll_no": "21010099",
                "course": "B.Tech",
                "branch": "IT",
                "section": "B",
                "cgpa": "8.75",
                "active_backlogs": "0",
                "phone": "9876501234",
                "resume": resume,
            },
        )
        self.assertRedirects(resp, reverse("placements:student_dashboard"))
        created_user = User.objects.get(username="21010099")
        self.assertEqual(created_user.role, User.Role.STUDENT)
        self.assertEqual(created_user.student_profile.roll_no, "21010099")
        self.assertTrue(bool(created_user.student_profile.resume))

    def test_admin_update_application_and_csv_export(self):
        app = apply_to_drive(self.student, self.dream_drive)
        self.client.login(username="admin_user", password="Password@123")

        resp_get = self.client.get(reverse("placements:admin_application_update", args=[app.pk]))
        self.assertEqual(resp_get.status_code, 200)
        self.assertContains(resp_get, f'href="{reverse("placements:admin_applications_list")}"')

        offer_pdf = SimpleUploadedFile(
            "offer.pdf", b"%PDF-1.4 offer letter", content_type="application/pdf"
        )
        resp = self.client.post(
            reverse("placements:admin_application_update", args=[app.pk]),
            {
                "status": Application.Status.PLACED,
                "offer_letter": offer_pdf,
                "remarks": "Congratulations!",
                "next": reverse("placements:admin_applications_list"),
            },
        )
        self.assertRedirects(resp, reverse("placements:admin_applications_list"))
        self.student.refresh_from_db()
        self.assertEqual(self.student.offer_count, 1)
        self.assertEqual(self.student.highest_placed_category, CompanyCategory.DREAM)

        # Filtered CSV Export
        csv_resp = self.client.get(
            reverse("placements:admin_students_export_csv"),
            {"branch": "CSE", "placement_status": "placed"},
        )
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("text/csv", csv_resp["Content-Type"])
        csv_body = csv_resp.content.decode("utf-8-sig")
        self.assertIn("21010101", csv_body)
        self.assertIn("DreamSoft", csv_body)

    def test_offcampus_and_analytics_aggregation(self):
        OffCampusApplication.objects.create(
            student=self.student,
            company_name="Stripe",
            role="Backend Intern",
            package_lpa=Decimal("18.00"),
            applied_date=self.today,
            status=OffCampusApplication.Status.PLACED,
        )
        app = apply_to_drive(self.student, self.core_drive)
        app.status = Application.Status.PLACED
        app.save()

        analytics = build_analytics_data()
        self.assertEqual(analytics["kpis"]["total_students"], 1)
        self.assertEqual(analytics["kpis"]["placed_students"], 1)
        self.assertEqual(analytics["kpis"]["total_offers"], 1)
        self.assertEqual(analytics["kpis"]["offcampus_placed_count"], 1)

        # Management off-campus view
        self.client.login(username="mgmt_user", password="Password@123")
        resp = self.client.get(reverse("placements:management_offcampus_list"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Stripe")


class CampusMultiBranchAndSecurityTests(PlacementSystemTestBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.temp_media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.temp_media, True)

    def test_other_campus_courses_and_branches_placement_flow(self):
        mba_user = User.objects.create_user(
            username="24010011",
            first_name="Ritu",
            last_name="Sinha",
            email="ritu@student.edu",
            password="Password@123",
            role=User.Role.STUDENT,
        )
        mba_student = StudentProfile.objects.create(
            user=mba_user,
            roll_no="24010011",
            course="MBA",
            branch="FIN",
            section="A",
            cgpa=Decimal("8.20"),
            active_backlogs=0,
            phone="9876543211",
        )
        fin_drive = CompanyDrive.objects.create(
            company_name="FinEdge",
            job_role="Financial Analyst",
            job_description="Campus finance drive",
            package_lpa=Decimal("9.50"),
            category=CompanyCategory.CORE,
            min_cgpa=Decimal("7.00"),
            max_backlogs=0,
            eligible_courses=["MBA", "B.Com", "BBA"],
            eligible_branches=["FIN", "General"],
            drive_date=self.today + timedelta(days=10),
            application_deadline=self.today + timedelta(days=5),
            is_active=True,
        )

        # Engineering student is ineligible for MBA/FIN drive
        cse_res = evaluate_student_drive_eligibility(self.student, fin_drive)
        self.assertEqual(cse_res.status_badge, "Ineligible (Criteria)")

        # MBA/FIN student is eligible and can get placed
        mba_res = evaluate_student_drive_eligibility(mba_student, fin_drive)
        self.assertEqual(mba_res.status_badge, "Eligible")
        app = apply_to_drive(mba_student, fin_drive)
        app.status = Application.Status.PLACED
        app.save()
        mba_student.refresh_from_db()
        self.assertEqual(mba_student.offer_count, 1)

        analytics = build_analytics_data()
        self.assertTrue(any(row["course"] == "MBA" and row["placed"] == 1 for row in analytics["course_rows"]))

    def test_protected_media_prevents_unauthenticated_and_idor_leaks(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.student.resume = SimpleUploadedFile(
                "kiran_resume.pdf",
                b"%PDF-1.4 sample resume bytes",
                content_type="application/pdf",
            )
            self.student.save()
            media_url = self.student.resume.url

            other_user = User.objects.create_user(
                username="21010055",
                email="other@student.edu",
                password="Password@123",
                role=User.Role.STUDENT,
            )
            StudentProfile.objects.create(
                user=other_user,
                roll_no="21010055",
                course="BCA",
                branch="BCA",
                section="B",
                cgpa=Decimal("7.80"),
                active_backlogs=0,
                phone="9990001112",
            )

            # 1. Anonymous user blocked (redirected to login)
            anon_resp = self.client.get(media_url)
            self.assertEqual(anon_resp.status_code, 302)
            self.assertIn(reverse("placements:login"), anon_resp["Location"])

            # 2. Another student blocked (IDOR prevented -> 403)
            self.client.login(username="21010055", password="Password@123")
            idor_resp = self.client.get(media_url)
            self.assertEqual(idor_resp.status_code, 403)
            self.client.logout()

            # 3. Owner student allowed
            self.client.login(username="21010101", password="Password@123")
            owner_resp = self.client.get(media_url)
            self.assertEqual(owner_resp.status_code, 200)
            self.assertEqual(owner_resp["X-Content-Type-Options"], "nosniff")
            self.client.logout()

            # 4. Path traversal blocked
            self.client.login(username="admin_user", password="Password@123")
            trav_resp = self.client.get("/media/../db.sqlite3")
            self.assertIn(trav_resp.status_code, (403, 404))

    def test_magic_byte_pdf_validation_rejects_disguised_files(self):
        fake_pdf = SimpleUploadedFile(
            "malicious.pdf",
            b"<script>alert('xss')</script>",
            content_type="application/pdf",
        )
        with self.assertRaises(ValidationError):
            validate_pdf_file(fake_pdf)

    def test_csv_formula_injection_escaped_and_fhiring_branding(self):
        self.student_user.first_name = "=CMD|'calc'!A0"
        self.student_user.save()
        self.client.login(username="admin_user", password="Password@123")

        csv_resp = self.client.get(reverse("placements:admin_students_export_csv"))
        self.assertEqual(csv_resp.status_code, 200)
        body = csv_resp.content.decode("utf-8-sig")
        self.assertIn("'=CMD|'calc'!A0", body)

        dash_resp = self.client.get(reverse("placements:admin_dashboard"))
        self.assertContains(dash_resp, "F-HIRE")
        self.assertContains(dash_resp, "mobile-bottom-nav")
        self.assertContains(dash_resp, "manifest.webmanifest")

    def test_pwa_service_worker_and_offline_routes(self):
        sw_resp = self.client.get("/sw.js")
        self.assertEqual(sw_resp.status_code, 200)
        self.assertIn("application/javascript", sw_resp["Content-Type"])
        self.assertContains(sw_resp, "fhire-shell-v1")

        off_resp = self.client.get("/offline/")
        self.assertEqual(off_resp.status_code, 200)
        self.assertContains(off_resp, "You Are Offline")

        hz_resp = self.client.get("/healthz/")
        self.assertEqual(hz_resp.status_code, 200)
        self.assertEqual(hz_resp.json()["status"], "ok")

        rob_resp = self.client.get("/robots.txt")
        self.assertEqual(rob_resp.status_code, 200)
        self.assertContains(rob_resp, "Sitemap:")

        map_resp = self.client.get("/sitemap.xml")
        self.assertEqual(map_resp.status_code, 200)
        self.assertContains(map_resp, "<urlset")

    def test_login_rate_limiting_blocks_bruteforce(self):
        login_url = reverse("placements:login")
        for _ in range(8):
            resp = self.client.post(
                login_url,
                {"username": "21010101", "password": "WrongPassword!"},
            )
            self.assertEqual(resp.status_code, 200)

        blocked = self.client.post(
            login_url,
            {"username": "21010101", "password": "Password@123"},
        )
        self.assertEqual(blocked.status_code, 429)


class MobileAPITests(PlacementSystemTestBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.temp_media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.temp_media, True)

    def _auth_header(self, username, password="Password@123"):
        resp = self.client.post(
            "/api/v1/auth/login/",
            data={"username": username, "password": password},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        return {"HTTP_AUTHORIZATION": f"Bearer {resp.json()['access']}"}

    def test_api_register_apply_policy_offcampus_and_protected_file(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            resume = SimpleUploadedFile(
                "mobile_resume.pdf",
                b"%PDF-1.4 mobile resume",
                content_type="application/pdf",
            )
            reg_resp = self.client.post(
                "/api/v1/auth/register/",
                {
                    "first_name": "Tara",
                    "last_name": "Verma",
                    "email": "tara@student.edu",
                    "password": "StrongPass@2026",
                    "roll_no": "24010099",
                    "course": "MCA",
                    "branch": "MCA",
                    "section": "A",
                    "cgpa": "8.40",
                    "active_backlogs": "0",
                    "phone": "9876543219",
                    "resume": resume,
                },
            )
            self.assertEqual(reg_resp.status_code, 201)
            body = reg_resp.json()
            self.assertEqual(body["user"]["username"], "24010099")
            headers = {"HTTP_AUTHORIZATION": f"Bearer {body['access']}"}

            # Student can download own resume via JWT /api/v1/files/...
            resume_url = body["student_profile"]["resume_url"]
            rel_api_path = "/" + resume_url.split("/", 3)[-1]
            self.assertEqual(self.client.get(rel_api_path, **headers).status_code, 200)

            # Another student gets 403 on that file
            other_headers = self._auth_header("21010101")
            self.assertEqual(self.client.get(rel_api_path, **other_headers).status_code, 403)

            # Student off-campus CRUD
            off_resp = self.client.post(
                "/api/v1/student/offcampus/",
                data={
                    "company_name": "Razorpay",
                    "role": "SDE",
                    "package_lpa": "16.00",
                    "applied_date": str(self.today),
                    "status": "Applied",
                },
                content_type="application/json",
                **headers,
            )
            self.assertEqual(off_resp.status_code, 201)
            self.assertEqual(len(self.client.get("/api/v1/student/offcampus/", **headers).json()), 1)

    def test_api_student_apply_admin_update_and_management_readonly(self):
        stu_headers = self._auth_header("21010101")
        adm_headers = self._auth_header("admin_user")
        mgmt_headers = self._auth_header("mgmt_user")

        # Apply to Core drive via API
        apply_resp = self.client.post(
            f"/api/v1/student/drives/{self.core_drive.pk}/apply/",
            **stu_headers,
        )
        self.assertEqual(apply_resp.status_code, 201)
        app_id = apply_resp.json()["application"]["id"]

        # Admin marks Placed via API -> auto-syncs offer count & blocks Mass drive
        upd_resp = self.client.patch(
            f"/api/v1/admin/applications/{app_id}/",
            data={"status": "Placed", "remarks": "Selected"},
            content_type="application/json",
            **adm_headers,
        )
        self.assertEqual(upd_resp.status_code, 200)

        # Student now blocked from Mass drive via API
        mass_block = self.client.post(
            f"/api/v1/student/drives/{self.mass_drive.pk}/apply/",
            **stu_headers,
        )
        self.assertEqual(mass_block.status_code, 400)
        self.assertIn("Core", mass_block.json()["detail"])

        # Admin CSV export & analytics via API
        self.assertEqual(
            self.client.get("/api/v1/admin/students/export-csv/", **adm_headers).status_code,
            200,
        )
        self.assertEqual(
            self.client.get("/api/v1/management/analytics/", **mgmt_headers).status_code,
            200,
        )
        # Management blocked from Admin write endpoints
        self.assertEqual(
            self.client.post("/api/v1/admin/drives/", data={}, content_type="application/json", **mgmt_headers).status_code,
            403,
        )


class RollNoAdminApprovalAndSingleSessionTests(PlacementSystemTestBase):
    def setUp(self):
        super().setUp()
        cache.clear()

    def test_student_roll_number_validation_duplicate_block_and_sidebar_display(self):
        # Register page has no separate username field
        reg_page = self.client.get(reverse("placements:register"))
        self.assertEqual(reg_page.status_code, 200)
        self.assertNotContains(reg_page, 'name="username"')

        # Non-numeric roll number rejected
        bad_resp = self.client.post(
            reverse("placements:register"),
            {
                "first_name": "Test",
                "last_name": "Student",
                "email": "badroll@student.edu",
                "roll_no": "21CSE999",
                "password1": "ComplexPass@2026",
                "password2": "ComplexPass@2026",
                "course": "B.Tech",
                "branch": "CSE",
                "section": "A",
                "cgpa": "8.00",
                "active_backlogs": "0",
                "phone": "9876543210",
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, "numeric digits only")

        # Duplicate roll number blocked with exact required error message
        dup_resp = self.client.post(
            reverse("placements:register"),
            {
                "first_name": "Duplicate",
                "last_name": "User",
                "email": "dup@student.edu",
                "roll_no": "21010101",
                "password1": "ComplexPass@2026",
                "password2": "ComplexPass@2026",
                "course": "B.Tech",
                "branch": "CSE",
                "section": "A",
                "cgpa": "8.00",
                "active_backlogs": "0",
                "phone": "9876543210",
            },
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertContains(
            dup_resp,
            "This Roll Number is already registered with another account. Please contact placement officials.",
        )

        # Student logs in using numeric Roll No and sidebar displays Roll No (not @username)
        login_resp = self.client.post(
            reverse("placements:login"),
            {"username": "21010101", "password": "Password@123"},
            follow=True,
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertContains(login_resp, "Kiran Kumar")
        self.assertContains(login_resp, "Roll No: 21010101")
        self.assertNotContains(login_resp, "@21010101")

    def test_admin_registration_pending_approval_and_main_admin_approve_reject(self):
        login_page = self.client.get(reverse("placements:login"))
        self.assertContains(login_page, "Create Admin Account")

        # Register admin1 (pending approval)
        reg_resp = self.client.post(
            reverse("placements:register_admin"),
            {
                "username": "admin1",
                "staff_id": "STAFF901",
                "first_name": "Ramesh",
                "last_name": "Verma",
                "email": "admin1@college.edu",
                "mobile_number": "9876543210",
                "password1": "AdminPass@2026",
                "password2": "AdminPass@2026",
            },
        )
        self.assertRedirects(reg_resp, reverse("placements:login"))
        pending = User.objects.get(username="admin1")
        self.assertEqual(pending.role, User.Role.PLACEMENT_ADMIN)
        self.assertFalse(pending.is_approved)

        # Unapproved admin1 cannot log in
        blocked_login = self.client.post(
            reverse("placements:login"),
            {"username": "admin1", "password": "AdminPass@2026"},
        )
        self.assertEqual(blocked_login.status_code, 200)
        self.assertContains(blocked_login, "pending approval from the Main Placement Admin")

        # Main Placement Admin sees Pending Admin Approvals and approves admin1
        self.client.login(username="admin_user", password="Password@123")
        dash_resp = self.client.get(reverse("placements:admin_dashboard"))
        self.assertContains(dash_resp, "Pending Admin Approvals")
        self.assertContains(dash_resp, "STAFF901")

        app_resp = self.client.post(
            reverse("placements:admin_approve_user", args=[pending.pk]),
            {"next": reverse("placements:admin_approvals_list")},
        )
        self.assertRedirects(app_resp, reverse("placements:admin_approvals_list"))
        pending.refresh_from_db()
        self.assertTrue(pending.is_approved)
        self.client.logout()

        # Approved admin1 can log in, but cannot approve other admins (403)
        ok_login = self.client.post(
            reverse("placements:login"),
            {"username": "admin1", "password": "AdminPass@2026"},
        )
        self.assertRedirects(ok_login, reverse("placements:admin_dashboard"))
        self.assertEqual(
            self.client.get(reverse("placements:admin_approvals_list")).status_code,
            403,
        )
        self.client.logout()

        # Register admin2 and have Main Admin reject/delete it
        self.client.post(
            reverse("placements:register_admin"),
            {
                "username": "admin2",
                "staff_id": "STAFF902",
                "first_name": "Test",
                "last_name": "Two",
                "email": "admin2@college.edu",
                "mobile_number": "9876543211",
                "password1": "AdminPass@2026",
                "password2": "AdminPass@2026",
            },
        )
        admin2 = User.objects.get(username="admin2")
        self.client.login(username="admin_user", password="Password@123")
        self.client.post(reverse("placements:admin_reject_user", args=[admin2.pk]))
        self.assertFalse(User.objects.filter(username="admin2").exists())

    def test_placement_admin_student_crud_create_edit_and_delete(self):
        self.client.login(username="admin_user", password="Password@123")

        # Create student manually
        create_resp = self.client.post(
            reverse("placements:admin_student_create"),
            {
                "first_name": "Sanya",
                "last_name": "Roy",
                "email": "sanya@student.edu",
                "roll_no": "2205001",
                "password1": "StudentPass@2026",
                "password2": "StudentPass@2026",
                "course": "BCA",
                "branch": "BCA",
                "section": "A",
                "cgpa": "8.60",
                "active_backlogs": "0",
                "phone": "9811122233",
            },
        )
        self.assertRedirects(create_resp, reverse("placements:admin_students_list"))
        profile = StudentProfile.objects.get(roll_no="2205001")
        self.assertEqual(profile.user.username, "2205001")

        # Edit student: correct roll_no and reset password
        edit_resp = self.client.post(
            reverse("placements:admin_student_update", args=[profile.pk]),
            {
                "first_name": "Sanya",
                "last_name": "Sen",
                "email": "sanya@student.edu",
                "roll_no": "2205099",
                "course": "BCA",
                "branch": "BCA",
                "section": "B",
                "cgpa": "8.85",
                "active_backlogs": "0",
                "phone": "9811122233",
                "new_password": "ResetPass@2026",
            },
        )
        self.assertRedirects(edit_resp, reverse("placements:admin_student_detail", args=[profile.pk]))
        profile.refresh_from_db()
        self.assertEqual(profile.roll_no, "2205099")
        self.assertEqual(profile.user.username, "2205099")
        self.assertTrue(profile.user.check_password("ResetPass@2026"))

        # Delete student -> frees old roll_no for reuse
        del_resp = self.client.post(reverse("placements:admin_student_delete", args=[profile.pk]))
        self.assertRedirects(del_resp, reverse("placements:admin_students_list"))
        self.assertFalse(StudentProfile.objects.filter(roll_no="2205099").exists())
        self.assertFalse(User.objects.filter(username="2205099").exists())

    def test_single_device_session_enforcement_logs_out_older_browser(self):
        browser1 = Client()
        browser2 = Client()

        # Browser 1 logs in
        r1 = browser1.post(
            reverse("placements:login"),
            {"username": "21010101", "password": "Password@123"},
        )
        self.assertRedirects(r1, reverse("placements:student_dashboard"))
        self.assertEqual(browser1.get(reverse("placements:student_dashboard")).status_code, 200)

        # Browser 2 logs in with same account -> rotates active_session_token
        r2 = browser2.post(
            reverse("placements:login"),
            {"username": "21010101", "password": "Password@123"},
        )
        self.assertRedirects(r2, reverse("placements:student_dashboard"))
        self.assertEqual(browser2.get(reverse("placements:student_dashboard")).status_code, 200)

        # Browser 1's next request is invalidated and redirected to login with exact warning
        kicked = browser1.get(reverse("placements:student_dashboard"), follow=True)
        self.assertRedirects(kicked, reverse("placements:login"))
        self.assertContains(
            kicked,
            "You have been logged out because your account was signed in on another device.",
        )

    def test_account_profile_section_for_placement_admin_approved_admin_and_dean(self):
        # Create and approve a secondary admin account
        approved_admin = User.objects.create_user(
            username="admin_sub",
            email="adminsub@college.edu",
            password="Password@123",
            first_name="Sub",
            last_name="Admin",
            role=User.Role.PLACEMENT_ADMIN,
            staff_id="STAFF801",
            mobile_number="9876543200",
            is_approved=True,
        )

        # Verify Main Placement Admin, Approved Admin, and College Management (Dean)
        for account, dash_name, new_staff_id in [
            (self.admin_user, "placements:admin_dashboard", "STAFF001A"),
            (approved_admin, "placements:admin_dashboard", "STAFF802"),
            (self.mgmt_user, "placements:management_dashboard", "DEAN001"),
        ]:
            self.client.login(username=account.username, password="Password@123")
            dash = self.client.get(reverse(dash_name))
            self.assertEqual(dash.status_code, 200)
            self.assertContains(dash, reverse("placements:account_profile"))

            profile_page = self.client.get(reverse("placements:account_profile"))
            self.assertEqual(profile_page.status_code, 200)
            self.assertContains(profile_page, f"@{account.username}")

            expected_first = f"{account.first_name or account.username}Updated"
            upd = self.client.post(
                reverse("placements:account_profile"),
                {
                    "first_name": expected_first,
                    "last_name": account.last_name or "Official",
                    "email": f"updated_{account.username}@college.edu",
                    "staff_id": new_staff_id,
                    "mobile_number": "9988776655",
                },
            )
            self.assertRedirects(upd, reverse("placements:account_profile"))
            account.refresh_from_db()
            self.assertEqual(account.first_name, expected_first)
            self.assertEqual(account.email, f"updated_{account.username}@college.edu")
            self.assertEqual(account.staff_id, new_staff_id)
            self.assertEqual(account.mobile_number, "9988776655")
            self.client.logout()

        # Duplicate staff_id is blocked
        self.client.login(username=approved_admin.username, password="Password@123")
        dup_resp = self.client.post(
            reverse("placements:account_profile"),
            {
                "first_name": "Sub",
                "last_name": "Admin",
                "email": "updated_admin_sub@college.edu",
                "staff_id": "DEAN001",
                "mobile_number": "9988776655",
            },
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertContains(dup_resp, "This Staff ID is already registered with another account.")
        self.client.logout()

        # Student accessing /account/profile/ redirects cleanly to student_profile
        self.client.login(username="21010101", password="Password@123")
        stu_resp = self.client.get(reverse("placements:account_profile"))
        self.assertRedirects(stu_resp, reverse("placements:student_profile"))

    def test_student_support_question_and_admin_reply_flow(self):
        # Student asks a support question
        self.client.login(username="21010101", password="Password@123")
        ask_resp = self.client.post(
            reverse("placements:student_support"),
            {
                "category": SupportQuery.Category.ELIGIBILITY,
                "subject": "Dream Drive CGPA Query",
                "question": "My updated 8.9 CGPA is not reflected yet.",
            },
        )
        self.assertRedirects(ask_resp, reverse("placements:student_support"))
        query = SupportQuery.objects.get(subject="Dream Drive CGPA Query")
        self.assertEqual(query.status, SupportQuery.Status.OPEN)

        # Student sees the question on their support page while awaiting reply
        stu_page = self.client.get(reverse("placements:student_support"))
        self.assertEqual(stu_page.status_code, 200)
        self.assertContains(stu_page, "My updated 8.9 CGPA is not reflected yet.")
        self.client.logout()

        # Admin sees the question in dashboard & Support Queries page and replies
        self.client.login(username="admin_user", password="Password@123")
        adm_dash = self.client.get(reverse("placements:admin_dashboard"))
        self.assertContains(adm_dash, "Dream Drive CGPA Query")

        adm_support = self.client.get(reverse("placements:admin_support_list"))
        self.assertEqual(adm_support.status_code, 200)
        self.assertContains(adm_support, "My updated 8.9 CGPA is not reflected yet.")

        reply_resp = self.client.post(
            reverse("placements:admin_support_reply", args=[query.pk]),
            {
                "status": SupportQuery.Status.REPLIED,
                "admin_reply": "We have verified your marksheet and updated CGPA.",
            },
        )
        self.assertRedirects(reply_resp, reverse("placements:admin_support_list"))
        query.refresh_from_db()
        self.assertEqual(query.status, SupportQuery.Status.REPLIED)
        self.assertEqual(query.replied_by, self.admin_user)

        # Reply appears in both Admin Support section and Student Support section
        adm_after = self.client.get(reverse("placements:admin_support_list"))
        self.assertContains(adm_after, "We have verified your marksheet and updated CGPA.")
        self.client.logout()

        self.client.login(username="21010101", password="Password@123")
        stu_after = self.client.get(reverse("placements:student_support"))
        self.assertContains(stu_after, "We have verified your marksheet and updated CGPA.")
