"""Management command to seed sample users, drives, and applications for quick evaluation."""

from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone

from placements.models import (
    Application,
    CompanyCategory,
    CompanyDrive,
    OffCampusApplication,
    StudentProfile,
    User,
)


class Command(BaseCommand):
    help = "Seed sample Placement Admin, College Management, Students, Drives, and Applications."

    def handle(self, *args, **options):
        today = timezone.localdate()

        admin_user, created = User.objects.get_or_create(
            username="placement_admin",
            defaults={
                "first_name": "Ayush",
                "last_name": "Srivastav",
                "email": "placement.admin@college.edu",
                "role": User.Role.PLACEMENT_ADMIN,
                "is_staff": False,
            },
        )
        if created:
            admin_user.set_password("Admin@1234")
            admin_user.save()
        elif (
            admin_user.first_name != "Ayush"
            or admin_user.last_name != "Srivastav"
            or admin_user.is_staff
        ):
            admin_user.first_name = "Ayush"
            admin_user.last_name = "Srivastav"
            admin_user.is_staff = False
            admin_user.save(update_fields=["first_name", "last_name", "is_staff"])

        mgmt_user, created = User.objects.get_or_create(
            username="college_dean",
            defaults={
                "first_name": "Dr. Rajesh",
                "last_name": "Kulkarni",
                "email": "dean@college.edu",
                "role": User.Role.MANAGEMENT,
            },
        )
        if created:
            mgmt_user.set_password("Dean@1234")
            mgmt_user.save()

        student_specs = [
            ("aarav_cse", "Aarav", "Verma", "21CSE001", "B.Tech", "CSE", "A", Decimal("8.95"), 0),
            ("diya_cse", "Diya", "Nair", "21CSE002", "B.Tech", "CSE", "A", Decimal("9.20"), 0),
            ("rohan_it", "Rohan", "Mehta", "21IT014", "B.Tech", "IT", "B", Decimal("7.60"), 0),
            ("sneha_ece", "Sneha", "Patel", "21ECE021", "B.Tech", "ECE", "A", Decimal("8.10"), 0),
            ("vikram_me", "Vikram", "Rao", "21ME009", "B.Tech", "ME", "B", Decimal("6.80"), 1),
            ("ananya_aids", "Ananya", "Iyer", "21AI005", "B.Tech", "AIDS", "A", Decimal("8.50"), 0),
            ("kabir_mca", "Kabir", "Singh", "24MCA012", "MCA", "MCA", "A", Decimal("8.30"), 0),
            ("nisha_mba", "Nisha", "Gupta", "24MBA018", "MBA", "FIN", "A", Decimal("8.05"), 0),
            ("arjun_bca", "Arjun", "Das", "23BCA007", "BCA", "BCA", "B", Decimal("7.90"), 0),
        ]

        students = {}
        for uname, fname, lname, roll, course, branch, sec, cgpa, backlogs in student_specs:
            user, u_created = User.objects.get_or_create(
                username=uname,
                defaults={
                    "first_name": fname,
                    "last_name": lname,
                    "email": f"{uname}@student.college.edu",
                    "role": User.Role.STUDENT,
                },
            )
            if u_created:
                user.set_password("Student@1234")
                user.save()
            profile, p_created = StudentProfile.objects.get_or_create(
                user=user,
                defaults={
                    "roll_no": roll,
                    "course": course,
                    "branch": branch,
                    "section": sec,
                    "cgpa": cgpa,
                    "active_backlogs": backlogs,
                    "phone": "9876543210",
                },
            )
            if not p_created and profile.branch == "CA":
                profile.branch = branch
                profile.save(update_fields=["branch"])
            students[uname] = profile

        drives_specs = [
            (
                "Infosys",
                "Systems Engineer",
                CompanyCategory.MASS,
                Decimal("4.50"),
                Decimal("6.50"),
                1,
                ["B.Tech", "MCA"],
                ["CSE", "IT", "AIDS", "ECE", "EEE", "ME"],
                "Join Infosys Digital Delivery teams working on enterprise modernization.",
            ),
            (
                "Bosch Global",
                "Embedded & Core Engineer",
                CompanyCategory.CORE,
                Decimal("8.20"),
                Decimal("7.50"),
                0,
                ["B.Tech"],
                ["CSE", "ECE", "EEE", "ME"],
                "Work on automotive firmware, ADAS systems, and IoT platforms.",
            ),
            (
                "Atlassian",
                "Software Development Engineer",
                CompanyCategory.DREAM,
                Decimal("24.00"),
                Decimal("8.00"),
                0,
                ["B.Tech", "M.Tech"],
                ["CSE", "IT", "AIDS"],
                "Build scalable cloud collaboration products for global engineering teams.",
            ),
            (
                "Deloitte USI",
                "Analyst - Technology Consulting",
                CompanyCategory.CORE,
                Decimal("7.60"),
                Decimal("7.00"),
                0,
                ["B.Tech", "MCA", "MBA", "BCA"],
                ["CSE", "IT", "AIDS", "AIML", "ECE", "BCA", "MCA", "FIN", "General"],
                "Deliver cloud architecture and enterprise transformation engagements.",
            ),
            (
                "TCS Campus Hiring",
                "Graduate Engineer & Associate Trainee",
                CompanyCategory.MASS,
                Decimal("4.20"),
                Decimal("6.00"),
                1,
                ["B.Tech", "M.Tech", "BCA", "MCA", "B.Sc", "BBA", "MBA", "B.Com"],
                ["CSE", "IT", "AIDS", "AIML", "CyberSecurity", "ECE", "EEE", "ME", "CE", "BCA", "MCA", "DS", "FIN", "MKT", "General"],
                "Pan-campus recruitment open across major engineering, computer applications, sciences, and management streams.",
            ),
        ]

        drives = {}
        for cname, role, cat, pkg, min_cgpa, max_bl, courses, branches, jd in drives_specs:
            drive, d_created = CompanyDrive.objects.get_or_create(
                company_name=cname,
                job_role=role,
                defaults={
                    "category": cat,
                    "package_lpa": pkg,
                    "min_cgpa": min_cgpa,
                    "max_backlogs": max_bl,
                    "eligible_courses": courses,
                    "eligible_branches": branches,
                    "application_deadline": today + timedelta(days=14),
                    "drive_date": today + timedelta(days=20),
                    "job_description": jd,
                    "is_active": True,
                    "created_by": admin_user,
                },
            )
            if not d_created and cname in ("Deloitte USI", "TCS Campus Hiring"):
                drive.eligible_courses = courses
                drive.eligible_branches = branches
                drive.save(update_fields=["eligible_courses", "eligible_branches"])
            drives[cname] = drive

        sample_apps = [
            ("aarav_cse", "Infosys", Application.Status.PLACED),
            ("aarav_cse", "Atlassian", Application.Status.PLACED),
            ("diya_cse", "Atlassian", Application.Status.PLACED),
            ("rohan_it", "Infosys", Application.Status.PLACED),
            ("sneha_ece", "Bosch Global", Application.Status.PLACED),
            ("ananya_aids", "Deloitte USI", Application.Status.SHORTLISTED),
        ]
        for uname, cname, status in sample_apps:
            app, _ = Application.objects.get_or_create(
                student=students[uname],
                drive=drives[cname],
                defaults={"status": status},
            )
            if app.status != status:
                app.status = status
                app.save()

        OffCampusApplication.objects.get_or_create(
            student=students["sneha_ece"],
            company_name="Qualcomm",
            role="Associate Engineer",
            defaults={
                "package_lpa": Decimal("14.50"),
                "applied_date": today - timedelta(days=10),
                "status": OffCampusApplication.Status.PLACED,
                "notes": "Cleared 3 technical rounds off-campus.",
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Sample data seeded! Accounts: placement_admin / Admin@1234, "
                "college_dean / Dean@1234, students (e.g. aarav_cse, diya_cse) / Student@1234"
            )
        )
