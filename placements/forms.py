"""Django forms for authentication, profiles, company drives, applications, and filters."""

from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    UserCreationForm,
)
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
    User,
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


class StyledAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({"placeholder": "Enter your username"})
        self.fields["password"].widget.attrs.update({"placeholder": "Enter your password"})
        _apply_bootstrap_classes(self)


class StyledPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)


class StudentRegistrationForm(UserCreationForm):
    """Student self-registration combining User account and StudentProfile academic fields."""

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)

    roll_no = forms.CharField(max_length=30, required=True, label="Roll Number")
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
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_roll_no(self):
        roll_no = self.cleaned_data["roll_no"].strip().upper()
        if StudentProfile.objects.filter(roll_no__iexact=roll_no).exists():
            raise forms.ValidationError("This Roll Number is already registered.")
        return roll_no

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.STUDENT
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.email = self.cleaned_data["email"].strip().lower()
        if commit:
            user.save()
            StudentProfile.objects.create(
                user=user,
                roll_no=self.cleaned_data["roll_no"],
                course=self.cleaned_data["course"],
                branch=self.cleaned_data["branch"],
                section=self.cleaned_data["section"],
                cgpa=self.cleaned_data["cgpa"],
                active_backlogs=self.cleaned_data["active_backlogs"],
                phone=self.cleaned_data["phone"].strip(),
                resume=self.cleaned_data.get("resume"),
            )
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


class StudentProfileUpdateForm(forms.ModelForm):
    section = forms.ChoiceField(choices=SECTION_CHOICES)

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
        roll_no = self.cleaned_data["roll_no"].strip().upper()
        qs = StudentProfile.objects.filter(roll_no__iexact=roll_no)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("This Roll Number is already assigned to another student.")
        return roll_no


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
        widget=forms.TextInput(attrs={"placeholder": "Username, Name, or Roll No"}),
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
