# مسؤولًا عن الواجهة الإدارية

from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.core.paginator import Paginator
from django.db.models import Avg
from django.shortcuts import render, redirect
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from registry.models import Citizen, Vehicle, Document

from .models import ApiRequestLog
from .decorators import admin_required


@never_cache
def login_view(request):

    if request.user.is_authenticated and request.user.is_superuser:
        return redirect('portal:dashboard_view')

    form = AuthenticationForm(
        request=request,
        data=request.POST if request.method == 'POST' else None
    )

    if request.method == 'POST' and form.is_valid():

        user = form.get_user()

        if user.is_superuser:
            login(request, user)
            return redirect('portal:dashboard_view')

        form.add_error(None, 'هذا الحساب غير مصرح له بالدخول.')

    return render(request, 'portal/login.html', {'form': form})


@require_POST
@admin_required
def logout_view(request):

    logout(request)

    return redirect('portal:login_view')


@never_cache
@admin_required
def dashboard_view(request):

    today = timezone.localdate()

    logs = ApiRequestLog.objects.all()

    today_logs = logs.filter(created_at__date=today)

    average_duration = today_logs.aggregate(
        average=Avg('duration_ms')
    )['average']

    context = {
        'total_requests': logs.count(),
        'today_requests': today_logs.count(),
        'successful_requests': today_logs.filter(
            status_code__gte=200,
            status_code__lt=300
        ).count(),
        'average_duration': round(average_duration or 0),
        'citizens_count': Citizen.objects.count(),
        'vehicles_count': Vehicle.objects.count(),
        'documents_count': Document.objects.count(),
        'logs': logs[:5],
    }

    return render(request, 'portal/dashboard.html', context)


@never_cache
@admin_required
def logs_view(request):

    logs = ApiRequestLog.objects.all()

    query = request.GET.get('q', '').strip()[:200]
    status = request.GET.get('status', '')

    if query:
        logs = logs.filter(endpoint__icontains=query)

    if status == 'success':
        logs = logs.filter(
            status_code__gte=200,
            status_code__lt=300
        )

    elif status == 'client_error':
        logs = logs.filter(
            status_code__gte=400,
            status_code__lt=500
        )

    elif status == 'server_error':
        logs = logs.filter(status_code__gte=500)

    paginator = Paginator(logs, 15)

    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'logs': page_obj.object_list,
        'page_obj': page_obj,
        'query': query,
        'status': status,
    }

    return render(request, 'portal/logs.html', context)


@never_cache
@admin_required
def records_view(request):

    record_type = request.GET.get('type', 'citizens')

    models = {
        'citizens': Citizen,
        'vehicles': Vehicle,
        'documents': Document,
    }

    if record_type not in models:
        record_type = 'citizens'

    records = models[record_type].objects.order_by('-pk')

    paginator = Paginator(records, 15)

    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'record_type': record_type,
        'page_obj': page_obj,
        'records': page_obj.object_list,
    }

    return render(request, 'portal/records.html', context)


@require_POST
def toggle_theme_view(request):

    current_theme = request.session.get('portal_theme', 'light')

    request.session['portal_theme'] = (
        'dark' if current_theme == 'light' else 'light'
    )

    next_url = request.POST.get('next', '/')

    if url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        return redirect(next_url)

    return redirect('portal:dashboard_view')