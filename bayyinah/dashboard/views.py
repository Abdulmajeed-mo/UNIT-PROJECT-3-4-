from django.shortcuts import render, redirect
from django.http import HttpRequest
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.utils.dateparse import parse_date
from inquiries.models import Inquiry
from organizations.utils import get_user_organization


def get_visible_inquiries(user, organization):
    inquiries = Inquiry.objects.filter(organization=organization)
    if not user.membership.is_manager():
        inquiries = inquiries.filter(created_by=user)
    return inquiries


@login_required
def dashboard_view(request: HttpRequest):
    organization = get_user_organization(request.user)
    if organization is None:
        if request.user.is_superuser:
            return redirect("organizations:change_requests_view")
        return render(request, "403.html", status=403)

    is_manager = request.user.membership.is_manager()
    inquiries = get_visible_inquiries(request.user, organization)

    counts = inquiries.aggregate(
        total=Count("id"),
        verified=Count("id", filter=Q(status=Inquiry.Status.VERIFIED)),
        review=Count("id", filter=Q(status=Inquiry.Status.REVIEW)),
        failed=Count("id", filter=Q(status=Inquiry.Status.FAILED)),
        drafts=Count("id", filter=Q(status=Inquiry.Status.DRAFT)),
    )

    needs_attention = inquiries.filter(
        Q(status=Inquiry.Status.REVIEW)
        | Q(created_by=request.user, status__in=[Inquiry.Status.DRAFT, Inquiry.Status.UNAVAILABLE])
    ).order_by("-updated_at")[:5]

    latest_inquiries = inquiries.select_related("created_by").order_by("-created_at")[:5]

    team = None
    if is_manager:
        team = User.objects.filter(membership__organization=organization).annotate(
            total=Count("inquiries"),
            verified=Count("inquiries", filter=Q(inquiries__status=Inquiry.Status.VERIFIED)),
            failed=Count("inquiries", filter=Q(inquiries__status=Inquiry.Status.FAILED)),
        ).order_by("-total", "first_name")

    return render(request, "dashboard/dashboard.html", {
        "organization": organization,
        "is_manager": is_manager,
        "counts": counts,
        "needs_attention": needs_attention,
        "latest_inquiries": latest_inquiries,
        "team": team,
    })


@login_required
def history_view(request: HttpRequest):
    organization = get_user_organization(request.user)
    if organization is None:
        return render(request, "403.html", status=403)

    is_manager = request.user.membership.is_manager()
    inquiries = get_visible_inquiries(request.user, organization).select_related("created_by")

    search = request.GET.get("search", "").strip()
    if search:
        inquiries = inquiries.filter(reference_number__icontains=search)

    selected_type = request.GET.get("type", "")
    if selected_type in Inquiry.InquiryType.values:
        inquiries = inquiries.filter(inquiry_type=selected_type)

    selected_status = request.GET.get("status", "")
    if selected_status in Inquiry.Status.values:
        inquiries = inquiries.filter(status=selected_status)

    date_from = parse_date(request.GET.get("from", ""))
    if date_from:
        inquiries = inquiries.filter(created_at__date__gte=date_from)

    date_to = parse_date(request.GET.get("to", ""))
    if date_to:
        inquiries = inquiries.filter(created_at__date__lte=date_to)

    selected_employee = request.GET.get("employee", "")
    if is_manager and selected_employee.isdigit():
        inquiries = inquiries.filter(created_by_id=selected_employee)

    sort = request.GET.get("sort", "newest")
    if sort == "oldest":
        inquiries = inquiries.order_by("created_at")
    else:
        inquiries = inquiries.order_by("-created_at")

    paginator = Paginator(inquiries, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    employees = None
    if is_manager:
        employees = User.objects.filter(membership__organization=organization).order_by("first_name")

    return render(request, "dashboard/history.html", {
        "page_obj": page_obj,
        "is_manager": is_manager,
        "types": Inquiry.InquiryType.choices,
        "statuses": Inquiry.Status.choices,
        "employees": employees,
        "search": search,
        "selected_type": selected_type,
        "selected_status": selected_status,
        "date_from": request.GET.get("from", ""),
        "date_to": request.GET.get("to", ""),
        "selected_employee": selected_employee,
        "sort": sort,
    })
