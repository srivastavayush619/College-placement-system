"""Automated test suite for RBAC, Placement Rules (Dream > Core > Mass), and Portal Workflows."""

from datetime import timedelta
from decimal import Decimal
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    Application,
    CompanyCategory,
    CompanyDrive,
    OffCampusApplication,
    StudentProfile,
    User,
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
        )
        self.mgmt_user = User.objects.create_user(
            username="mgmt_user",
            email="mgmt@college.edu",
            password="Password@123",
            role=User.Role.MANAGEMENT,
        )

        self.student_user = User.objects.create_user(
            username="stu_cse",
            first_name="Kiran",
            last_name="Kumar",
            email="kiran@student.edu",
            password="Password@123",
            role=User.Role.STUDENT,
        )
        self.student = StudentProfile.objects.create(
            user=self.student_user,
            roll_no="21CSE101",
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
        self.client.login(username="stu_cse", password="Password@123")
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
                "username": "new_student",
                "first_name": "Meera",
                "last_name": "Joshi",
                "email": "meera@student.edu",
                "password1": "ComplexPass@2026",
                "password2": "ComplexPass@2026",
                "roll_no": "21IT099",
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
        created_user = User.objects.get(username="new_student")
        self.assertEqual(created_user.role, User.Role.STUDENT)
        self.assertEqual(created_user.student_profile.roll_no, "21IT099")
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
        self.assertIn("21CSE101", csv_body)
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
