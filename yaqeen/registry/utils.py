import json


# التحقق من صحة صيغة رقم الهوية

def is_valid_national_id(national_id):
    return (
        isinstance(national_id, str)
        and len(national_id) == 10
        and national_id.isascii()
        and national_id.isdigit()
        and national_id[0] in ('1', '2')
    )


# إخفاء جزء من اسم صاحب الهوية لحماية الخصوصية

def mask_full_name(full_name):
    return ' '.join(
        word[0] + '*' * (len(word) - 1)
        for word in full_name.split()
    )


# قراءة بيانات الطلب والتأكد من صحة بنيتها
def parse_request_data(request):
    data = json.loads(request.body)

    if not isinstance(data, dict):
        raise ValueError

    return data