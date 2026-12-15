import requests

from django.conf import settings

# ذي الدالة تربط بينة مع يقين 
def yaqeen_request(endpoint, payload):
    url = f"{settings.YAQEEN_URL.rstrip('/')}/api/v1/{endpoint}/"

    headers = {
        'X-API-KEY': settings.YAQEEN_API_KEY
    }

    try:
        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=5
        )

        data = response.json()

        if not isinstance(data, dict):
            return {'available': False}

        return {
            'available': True,
            'status_code': response.status_code,
            'data': data
        }

    except (requests.RequestException, ValueError):
        return {'available': False}


def verify_identity(payload):
    return yaqeen_request('identity/verify', payload)


def verify_vehicle(payload):
    return yaqeen_request('vehicles/lookup', payload)


def verify_document(payload):
    return yaqeen_request('documents/lookup', payload)