"""Custom template tags and filters for UI badges and URL query preservation."""

from django import template

register = template.Library()


@register.filter
def category_badge_class(category):
    return {
        "Dream": "bg-purple text-white",
        "Core": "bg-info text-dark",
        "Mass": "bg-secondary text-white",
    }.get(category, "bg-secondary text-white")


@register.filter
def app_status_badge_class(status):
    return {
        "Applied": "bg-primary",
        "Shortlisted": "bg-info text-dark",
        "Interviewed": "bg-warning text-dark",
        "Placed": "bg-success",
        "Rejected": "bg-danger",
    }.get(status, "bg-secondary")


@register.filter
def support_status_badge_class(status):
    return {
        "Open": "bg-warning text-dark",
        "Replied": "bg-info text-dark",
        "Resolved": "bg-success",
    }.get(status, "bg-secondary")


@register.filter
def eligibility_badge_class(badge):
    return {
        "Eligible": "bg-success",
        "Applied": "bg-primary",
        "Ineligible (Criteria)": "bg-danger",
        "Blocked (Placement Policy)": "bg-warning text-dark",
    }.get(badge, "bg-secondary")


@register.filter
def join_list(items):
    if not items:
        return "All"
    return ", ".join(str(x) for x in items)
