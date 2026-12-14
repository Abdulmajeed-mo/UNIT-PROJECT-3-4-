from django.http import HttpResponse
from django.contrib.auth.decorators import login_required


@login_required
def new_inquiry_view(request):
    return HttpResponse('Not implemented yet', status=501)


@login_required
def inquiry_detail_view(request, inquiry_id):
    return HttpResponse('Not implemented yet', status=501)


