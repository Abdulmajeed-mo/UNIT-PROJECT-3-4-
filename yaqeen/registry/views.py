# مسؤولًا عن البيانات وخدمات API

from datetime import date

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .decorators import require_api_key
from .models import Citizen, Vehicle, Document

from .utils import ( is_valid_national_id, mask_full_name,  parse_request_data)


# دالة التحقق من الهويه
@csrf_exempt
@require_POST
@require_api_key
def verify_identity_view(request):
    try:
        data = parse_request_data(request)

        national_id = data['national_id']
        date_of_birth = date.fromisoformat(data['date_of_birth'])

        if (
            not is_valid_national_id(national_id)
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
        data = parse_request_data(request)

        national_id = data['national_id']
        date_of_birth = date.fromisoformat(data['date_of_birth'])

        sequence_number = data.get('sequence_number', '')
        plate_number = data.get('plate_number', '')
        plate_letters = data.get('plate_letters', '')

        if (
            not is_valid_national_id(national_id)
            or date_of_birth > date.today()
        ):
            raise ValueError

        if not all(
            isinstance(value, str)
            for value in (sequence_number, plate_number, plate_letters)
        ):
            raise ValueError
        if sequence_number and (
            not sequence_number.isascii()
            or not sequence_number.isdigit()
            or len(sequence_number) > 20
        ):
            raise ValueError

        if plate_number and (
            not plate_number.isascii()
            or not plate_number.isdigit()
            or len(plate_number) > 4
        ):
            raise ValueError

        if plate_letters and (
            len(plate_letters) != 3
            or not plate_letters.isalpha()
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
        data = parse_request_data(request)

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

        if not is_valid_national_id(holder_national_id):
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
