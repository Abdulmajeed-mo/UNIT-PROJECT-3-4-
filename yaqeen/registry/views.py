import json
from datetime import date
from .models import Citizen, Vehicle, Document
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.decorators.http import require_GET
from .decorators import require_api_key





# إخفاء جزء من اسم صاحب الهوية لحماية الخصوصية
def mask_full_name(full_name):
    return ' '.join(
        word[0] + '*' * (len(word) - 1)
        for word in full_name.split()
    )


# دالة التحقق من الهويه
@csrf_exempt
@require_POST
@require_api_key
def verify_identity_view(request):
    try:
        data = json.loads(request.body)

        national_id = data['national_id']
        date_of_birth = date.fromisoformat(data['date_of_birth'])

        if (
            not isinstance(national_id, str)
            or len(national_id) != 10
            or not national_id.isascii()
            or not national_id.isdigit()
            or national_id[0] not in ('1', '2')
            or date_of_birth > date.today()
        ):
            raise ValueError

    except (ValueError, KeyError, TypeError):
        return JsonResponse(
            {'error': 'Invalid or missing data'},
            status=400
        )

    try:
        citizen = Citizen.objects.get(national_id=national_id)

    except Citizen.DoesNotExist:
        return JsonResponse({'found': False}, status=404)

    if citizen.date_of_birth != date_of_birth:
        return JsonResponse({
            'found': True,
            'match': False,
            'data': {}
        })

    return JsonResponse({
        'found': True,
        'match': True,
        'data': {
            'full_name': mask_full_name(citizen.full_name),
            'nationality': citizen.nationality,
            'identity_expiry_date': citizen.identity_expiry_date
        }
    })

# دالة البحث عن المركبة
@csrf_exempt
@require_POST
@require_api_key
def lookup_vehicle_view(request):
    try:
        data = json.loads(request.body)

        national_id = data['national_id']
        date_of_birth = date.fromisoformat(data['date_of_birth'])

        sequence_number = data.get('sequence_number', '')
        plate_number = data.get('plate_number', '')
        plate_letters = data.get('plate_letters', '')

        if (
            not isinstance(national_id, str)
            or len(national_id) != 10
            or not national_id.isascii()
            or not national_id.isdigit()
            or national_id[0] not in ('1', '2')
            or date_of_birth > date.today()
        ):
            raise ValueError

        if not all(
            isinstance(value, str)
            for value in (sequence_number, plate_number, plate_letters)
        ):
            raise ValueError

        if sequence_number:
            if plate_number or plate_letters:
                raise ValueError

            lookup = {'sequence_number': sequence_number}

        elif plate_number and plate_letters:
            lookup = {
                'plate_number': plate_number,
                'plate_letters': plate_letters
            }

        else:
            raise ValueError

    except (ValueError, KeyError, TypeError):
        return JsonResponse(
            {'error': 'Invalid or missing data'},
            status=400
        )

    try:
        citizen = Citizen.objects.get(national_id=national_id)

    except Citizen.DoesNotExist:
        return JsonResponse({'found': False}, status=404)

    if citizen.date_of_birth != date_of_birth:
        return JsonResponse({
            'found': True,
            'match': False,
            'data': {}
        })

    try:
        vehicle = Vehicle.objects.get(**lookup)

    except Vehicle.DoesNotExist:
        return JsonResponse({'found': False}, status=404)

    if vehicle.owner_id != citizen.id:
        return JsonResponse({
            'found': True,
            'match': False,
            'data': {}
        })

    return JsonResponse({
        'found': True,
        'match': True,
        'data': {
            'sequence_number': vehicle.sequence_number,
            'plate_number': vehicle.plate_number,
            'plate_letters': vehicle.plate_letters,
            'make': vehicle.make,
            'model': vehicle.model,
            'model_year': vehicle.model_year,
            'color': vehicle.color,
            'registration_expiry_date': vehicle.registration_expiry_date,
            'inspection_expiry_date': vehicle.inspection_expiry_date,
            'identity_expiry_date': citizen.identity_expiry_date
        }
    })


# تستقبل رقم الوثيقة ونوعها ورقم هوية صاحبها وتتحقق من وجود الوثيقة وتطابق صاحبها ثم ترجع بياناتها
@csrf_exempt
@require_POST
@require_api_key
def lookup_document_view(request):
    try:
        data = json.loads(request.body)

        document_number = data['document_number']
        document_type = data['document_type']
        holder_national_id = data['holder_national_id']

        if not all(
            isinstance(value, str) and value.strip()
            for value in (
                document_number,
                document_type,
                holder_national_id
            )
        ):
            raise ValueError

        if (
            len(holder_national_id) != 10
            or not holder_national_id.isascii()
            or not holder_national_id.isdigit()
            or holder_national_id[0] not in ('1', '2')
        ):
            raise ValueError

    except (ValueError, KeyError, TypeError):
        return JsonResponse(
            {'error': 'Invalid or missing data'},
            status=400
        )

    try:
        document = Document.objects.get(
            document_number=document_number,
            document_type=document_type
        )

    except Document.DoesNotExist:
        return JsonResponse({'found': False}, status=404)

    if document.holder.national_id != holder_national_id:
        return JsonResponse({
            'found': True,
            'match': False,
            'data': {}
        })

    return JsonResponse({
        'found': True,
        'match': True,
        'data': {
            'document_number': document.document_number,
            'document_type': document.document_type,
            'issuing_authority': document.issuing_authority,
            'issue_date': document.issue_date,
            'expiry_date': document.expiry_date
        }
    })

# ذي الدالة تتاكد من أن خدمة يقين تعمل وتستجيب للطلبات
@require_GET
def health_view(request):
    return JsonResponse({
        'status': 'ok',
        'service': 'yaqeen'
    })