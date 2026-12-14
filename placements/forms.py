"""Django forms for authentication, profiles, company drives, applications, and filters."""

from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    UserCreationForm,
)
from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator
from django.db import transaction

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
    User,
    validate_alphanumeric_username,
    validate_numeric_roll_no,
    validate_pdf_file,
)


def _apply_bootstrap_classes(form):
    """Apply Bootstrap 5 form classes consistently to all widgets in a form."""
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, (forms.CheckboxInput,)):
            widget.attrs.setdefault("class", "form-check-input")
        elif isinstance(widget, forms.CheckboxSelectMultiple):
            widget.attrs.setdefault("class", "form-check-input")
        elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
            widget.attrs.setdefault("class", "form-select")
        else:
            existing = widget.attrs.get("class", "")
            if "form-control" not in existing:
                widget.attrs["class"] = f"{existing} form-control".strip()


DUPLICATE_ROLL_ERROR = (
    "This Roll Number is already registered with another account. "
    "Please contact placement officials."
)

validate_mobile = RegexValidator(
    regex=r"^\+?\d{7,15}$",
    message="Enter a valid mobile number (7 to 15 digits).",
)


class StyledAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Roll Number / Username"
        self.fields["username"].widget.attrs.update(
            {"placeholder": "Students: Numeric Roll No | Admins: Username"}
        )
        self.fields["password"].widget.attrs.update({"placeholder": "Enter your password"})
        _apply_bootstrap_classes(self)

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_placement_admin and not (
            user.is_approved or user.is_main_admin or user.is_superuser
        ):
            raise forms.ValidationError(
                "Your admin account is pending approval from the Main Placement Admin. "
                "You can log in once approved.",
                code="unapproved_admin",
            )


class StyledPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)


class StudentRegistrationForm(UserCreationForm):
    """Student self-registration using numeric Roll Number as login ID (no separate username)."""

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)

    roll_no = forms.CharField(
        max_length=15,
        required=True,
        label="Roll Number (Numeric, max 15 digits)",
        validators=[validate_numeric_roll_no],
        widget=forms.TextInput(
            attrs={"inputmode": "numeric", "pattern": r"\d{1,15}", "placeholder": "e.g. 2101001"}
        ),
    )
    course = forms.ChoiceField(choices=COURSE_CHOICES)
    branch = forms.ChoiceField(choices=BRANCH_CHOICES)
    section = forms.ChoiceField(choices=SECTION_CHOICES, initial="A")
    cgpa = forms.DecimalField(
        max_digits=4,
        decimal_places=2,
        min_value=0,
        max_value=10,
        label="Current CGPA (0 - 10)",
    )
    active_backlogs = forms.IntegerField(min_value=0, initial=0, label="Active Backlogs")
    phone = forms.CharField(max_length=20, required=True)
    resume = forms.FileField(
        required=False,
        validators=[validate_pdf_file],
        label="Resume (PDF, max 5 MB)",
        widget=forms.ClearableFileInput(attrs={"accept": ".pdf,application/pdf"}),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_roll_no(self):
        roll_no = self.cleaned_data["roll_no"].strip()
        if (
            StudentProfile.objects.filter(roll_no=roll_no).exists()
            or User.objects.filter(username=roll_no).exists()
        ):
            raise forms.ValidationError(DUPLICATE_ROLL_ERROR)
        return roll_no

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        roll_no = self.cleaned_data["roll_no"]
        user.username = roll_no
        user.role = User.Role.STUDENT
        user.is_approved = True
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.email = self.cleaned_data["email"].strip().lower()
        if commit:
            user.save()
            StudentProfile.objects.create(
                user=user,
                roll_no=roll_no,
                course=self.cleaned_data["course"],
                branch=self.cleaned_data["branch"],
                section=self.cleaned_data["section"],
                cgpa=self.cleaned_data["cgpa"],
                active_backlogs=self.cleaned_data["active_backlogs"],
                phone=self.cleaned_data["phone"].strip(),
                resume=self.cleaned_data.get("resume"),
            )
        return user


class AdminRegistrationForm(UserCreationForm):
    """Self-registration for Placement Admins (requires Main Placement Admin approval)."""

    username = forms.CharField(
        max_length=150,
        required=True,
        validators=[validate_alphanumeric_username],
        widget=forms.TextInput(attrs={"placeholder": "e.g. admin1, tpo_cell"}),
    )
    staff_id = forms.CharField(
        max_length=30,
        required=True,
        label="Staff ID",
        widget=forms.TextInput(attrs={"placeholder": "e.g. STAFF104"}),
    )
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    mobile_number = forms.CharField(
        max_length=20,
        required=True,
        validators=[validate_mobile],
        label="Mobile Number",
    )

    class Meta:
        model = User
        fields = (
            "username",
            "staff_id",
            "first_name",
            "last_name",
            "email",
            "mobile_number",
            "password1",
            "password2",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)

    def clean_username(self):
        uname = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=uname).exists():
            raise forms.ValidationError("This username is already taken.")
        return uname

    def clean_staff_id(self):
        staff_id = self.cleaned_data["staff_id"].strip().upper()
        if User.objects.filter(staff_id__iexact=staff_id).exists():
            raise forms.ValidationError("This Staff ID is already registered.")
        return staff_id

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.PLACEMENT_ADMIN
        user.is_approved = False
        user.is_main_admin = False
        user.staff_id = self.cleaned_data["staff_id"]
        user.mobile_number = self.cleaned_data["mobile_number"].strip()
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.email = self.cleaned_data["email"].strip().lower()
        if commit:
            user.save()
        return user


class UserProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("This email address is already in use.")
        return email


class StaffAccountProfileUpdateForm(forms.ModelForm):
    """Profile management form for Placement Admins, approved Admins, and College Management."""

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    staff_id = forms.CharField(
        max_length=30,
        required=False,
        label="Staff ID",
        widget=forms.TextInput(attrs={"placeholder": "e.g. STAFF104"}),
    )
    mobile_number = forms.CharField(
        max_length=20,
        required=False,
        label="Mobile Number",
        widget=forms.TextInput(attrs={"placeholder": "e.g. 9876543210"}),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "staff_id", "mobile_number")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("This email address is already in use.")
        return email

    def clean_staff_id(self):
        staff_id = (self.cleaned_data.get("staff_id") or "").strip().upper()
        if not staff_id:
            return None
        qs = User.objects.filter(staff_id__iexact=staff_id)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("This Staff ID is already registered with another account.")
        return staff_id

    def clean_mobile_number(self):
        mobile = (self.cleaned_data.get("mobile_number") or "").strip()
        if mobile:
            validate_mobile(mobile)
        return mobile

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.email = self.cleaned_data["email"].strip().lower()
        user.staff_id = self.cleaned_data.get("staff_id")
        user.mobile_number = self.cleaned_data.get("mobile_number", "")
        if commit:
            user.save()
        return user


class StudentProfileUpdateForm(forms.ModelForm):
    section = forms.ChoiceField(choices=SECTION_CHOICES)
    roll_no = forms.CharField(
        max_length=15,
        required=True,
        validators=[validate_numeric_roll_no],
        widget=forms.TextInput(attrs={"inputmode": "numeric", "pattern": r"\d{1,15}"}),
    )

    class Meta:
        model = StudentProfile
        fields = (
            "roll_no",
            "course",
            "branch",
            "section",
            "cgpa",
            "active_backlogs",
            "phone",
            "resume",
        )
        widgets = {
            "resume": forms.ClearableFileInput(attrs={"accept": ".pdf,application/pdf"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)

    def clean_roll_no(self):
        roll_no = self.cleaned_data["roll_no"].strip()
        qs = StudentProfile.objects.filter(roll_no=roll_no)
        user_qs = User.objects.filter(username=roll_no)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
            user_qs = user_qs.exclude(pk=self.instance.user_id)
        if qs.exists() or user_qs.exists():
            raise forms.ValidationError(DUPLICATE_ROLL_ERROR)
        return roll_no

    @transaction.atomic
    def save(self, commit=True):
        profile = super().save(commit=False)
        if commit:
            if profile.user.username != profile.roll_no:
                profile.user.username = profile.roll_no
                profile.user.save(update_fields=["username"])
            profile.save()
        return profile


class AdminStudentCreateForm(StudentRegistrationForm):
    """Placement Admin form to manually register a new student."""


class AdminStudentUpdateForm(forms.ModelForm):
    """Placement Admin form to edit a student's profile, roll number, and optional password reset."""

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    section = forms.ChoiceField(choices=SECTION_CHOICES)
    roll_no = forms.CharField(
        max_length=15,
        required=True,
        validators=[validate_numeric_roll_no],
        widget=forms.TextInput(attrs={"inputmode": "numeric", "pattern": r"\d{1,15}"}),
    )
    new_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"placeholder": "Leave blank to keep current password"}),
        label="Reset Password (Optional)",
    )

    class Meta:
        model = StudentProfile
        fields = (
            "roll_no",
            "course",
            "branch",
            "section",
            "cgpa",
            "active_backlogs",
            "phone",
            "resume",
        )
        widgets = {
            "resume": forms.ClearableFileInput(attrs={"accept": ".pdf,application/pdf"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["first_name"].initial = self.instance.user.first_name
            self.fields["last_name"].initial = self.instance.user.last_name
            self.fields["email"].initial = self.instance.user.email
        _apply_bootstrap_classes(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.user_id)
        if qs.exists():
            raise forms.ValidationError("This email address is already in use.")
        return email

    def clean_roll_no(self):
        roll_no = self.cleaned_data["roll_no"].strip()
        qs = StudentProfile.objects.filter(roll_no=roll_no)
        user_qs = User.objects.filter(username=roll_no)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
            user_qs = user_qs.exclude(pk=self.instance.user_id)
        if qs.exists() or user_qs.exists():
            raise forms.ValidationError(DUPLICATE_ROLL_ERROR)
        return roll_no

    def clean_new_password(self):
        pwd = self.cleaned_data.get("new_password") or ""
        if pwd:
            validate_password(pwd, self.instance.user if self.instance else None)
        return pwd

    @transaction.atomic
    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.email = self.cleaned_data["email"].strip().lower()
        user.username = profile.roll_no
        new_pwd = self.cleaned_data.get("new_password")
        if new_pwd:
            user.set_password(new_pwd)
        if commit:
            user.save()
            profile.save()
        return profile


class CompanyDriveForm(forms.ModelForm):
    eligible_courses = forms.MultipleChoiceField(
        choices=COURSE_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=True,
        label="Eligible Courses",
    )
    eligible_branches = forms.MultipleChoiceField(
        choices=BRANCH_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=True,
        label="Eligible Branches",
    )

    class Meta:
        model = CompanyDrive
        fields = (
            "company_name",
            "job_role",
            "category",
            "package_lpa",
            "location",
            "min_cgpa",
            "max_backlogs",
            "eligible_courses",
            "eligible_branches",
            "application_deadline",
            "drive_date",
            "is_active",
            "job_description",
        )
        widgets = {
            "application_deadline": forms.DateInput(attrs={"type": "date"}),
            "drive_date": forms.DateInput(attrs={"type": "date"}),
            "job_description": forms.Textarea(attrs={"rows": 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)
        if not self.instance.pk and not self.is_bound:
            self.initial["eligible_courses"] = ["B.Tech"]
            self.initial["eligible_branches"] = ["CSE", "IT", "AIDS", "ECE"]


class ApplicationStatusUpdateForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ("status", "offer_letter", "remarks")
        widgets = {
            "remarks": forms.Textarea(attrs={"rows": 2, "placeholder": "Optional interview/offer notes"}),
            "offer_letter": forms.ClearableFileInput(attrs={"accept": ".pdf,.doc,.docx"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)


class OffCampusStudentForm(forms.ModelForm):
    class Meta:
        model = OffCampusApplication
        fields = (
            "company_name",
            "role",
            "package_lpa",
            "applied_date",
            "status",
            "offer_letter",
            "notes",
        )
        widgets = {
            "applied_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
            "offer_letter": forms.ClearableFileInput(attrs={"accept": ".pdf,.doc,.docx"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)


class OffCampusAdminForm(forms.ModelForm):
    class Meta:
        model = OffCampusApplication
        fields = (
            "student",
            "company_name",
            "role",
            "package_lpa",
            "applied_date",
            "status",
            "offer_letter",
            "notes",
        )
        widgets = {
            "applied_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
            "offer_letter": forms.ClearableFileInput(attrs={"accept": ".pdf,.doc,.docx"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["student"].queryset = StudentProfile.objects.select_related("user").order_by("roll_no")
        _apply_bootstrap_classes(self)


class StudentFilterForm(forms.Form):
    PLACEMENT_FILTER_CHOICES = [
        ("", "All Placement Statuses"),
        ("placed", "Placed (1+ Offers)"),
        ("unplaced", "Unplaced (0 Offers)"),
        ("1_offer", "1 Offer"),
        ("2_offers", "2 Offers (Max Cap)"),
        (CompanyCategory.DREAM, "Highest: Dream"),
        (CompanyCategory.CORE, "Highest: Core"),
        (CompanyCategory.MASS, "Highest: Mass"),
    ]

    course = forms.ChoiceField(
        choices=[("", "All Courses")] + COURSE_CHOICES,
        required=False,
    )
    branch = forms.ChoiceField(
        choices=[("", "All Branches")] + BRANCH_CHOICES,
        required=False,
    )
    section = forms.ChoiceField(
        choices=[("", "All Sections")] + SECTION_CHOICES,
        required=False,
    )
    username = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Roll No, Name, or Username"}),
    )
    placement_status = forms.ChoiceField(
        choices=PLACEMENT_FILTER_CHOICES,
        required=False,
    )

    def __init__(self, *args, include_placement_status=True, **kwargs):
        super().__init__(*args, **kwargs)
        if not include_placement_status:
            self.fields.pop("placement_status", None)
        _apply_bootstrap_classes(self)


class OffCampusFilterForm(forms.Form):
    course = forms.ChoiceField(
        choices=[("", "All Courses")] + COURSE_CHOICES,
        required=False,
    )
    branch = forms.ChoiceField(
        choices=[("", "All Branches")] + BRANCH_CHOICES,
        required=False,
    )
    section = forms.ChoiceField(
        choices=[("", "All Sections")] + SECTION_CHOICES,
        required=False,
    )
    username = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Username, Roll No, or Company"}),
    )
    status = forms.ChoiceField(
        choices=[("", "All Statuses")] + list(OffCampusApplication.Status.choices),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)


class StudentSupportQueryForm(forms.ModelForm):
    """Form allowing a student to submit a placement support question."""

    class Meta:
        model = SupportQuery
        fields = ("category", "subject", "question")
        widgets = {
            "subject": forms.TextInput(
                attrs={"placeholder": "e.g. Need help with drive eligibility or CGPA correction"}
            ),
            "question": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Describe your issue or question clearly so Placement Admins can help...",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)

    def clean_subject(self):
        subject = (self.cleaned_data.get("subject") or "").strip()
        if not subject:
            raise forms.ValidationError("Please enter a short subject for your question.")
        return subject

    def clean_question(self):
        question = (self.cleaned_data.get("question") or "").strip()
        if not question:
            raise forms.ValidationError("Please describe your question or issue.")
        return question


class AdminSupportReplyForm(forms.ModelForm):
    """Form allowing Placement Admins to reply to and resolve a student support question."""

    class Meta:
        model = SupportQuery
        fields = ("status", "admin_reply")
        widgets = {
            "admin_reply": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Write your official reply for the student..."}
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)

    def clean_admin_reply(self):
        reply = (self.cleaned_data.get("admin_reply") or "").strip()
        if not reply:
            raise forms.ValidationError("Please enter a reply message before submitting.")
        return reply
