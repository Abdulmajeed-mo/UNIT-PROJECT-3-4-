import secrets
import uuid
import requests

from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import LoginOTP


def generate_otp():
    return f'{secrets.randbelow(1000000):06d}'

def send_otp_email(email, code):

    if not settings.RESEND_API_KEY:
        if settings.DEBUG:
            print(f"[LOCAL DEMO] Login OTP: {code}")
            return True

        return False

    url = 'https://api.resend.com/emails'

    headers = {
        'Authorization': f'Bearer {settings.RESEND_API_KEY}',
        'Content-Type': 'application/json'
    }

    payload = {
        'from': f'BAYYINAH <{settings.RESEND_FROM_EMAIL}>',
        'to': [email],
        'subject': 'BAYYINAH | Verification Code',
        'html': f'''
            <div style="font-family: Arial; text-align: center; padding: 30px;">

                <h1 style="color: #047857;">بيّــــــنة | BAYYINAH</h1>

                <p>رمز التحقق الخاص بك</p>
                <p>Your verification code</p>

                <h2 style="background: #ecfdf5; color: #047857;
                           letter-spacing: 8px; padding: 20px;
                           border-radius: 12px;">
                    {code}
                </h2>

                <p>الرمز صالح لمدة 5 دقائق.</p>
                <p>This code expires in 5 minutes.</p>

                <p>لا تشارك رمز التحقق مع أي شخص.</p>

            </div>
        '''
    }

    try:
        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=10
        )

        return response.status_code == 200

    except requests.RequestException:
        return False

def hash_otp(challenge_id, code):

    return salted_hmac(
        'bayyinah-login-otp',
        f'{challenge_id}:{code}',
        algorithm='sha256'
    ).hexdigest()


def issue_login_otp(user, previous_challenge=None):

    if not user.is_active or not user.email:
        return None, 'no_email'

    now = timezone.now()

    with transaction.atomic():

        otp, created = LoginOTP.objects.select_for_update().get_or_create(
            user=user
        )

        if previous_challenge and (
            str(otp.challenge_id) != previous_challenge
            or otp.is_used
        ):
            return None, 'invalid_session'

        if otp.last_sent_at:
            elapsed = (now - otp.last_sent_at).total_seconds()

            if elapsed < 60:
                return None, 'wait_before_resend'

        if now - otp.window_started_at >= timedelta(hours=1):
            otp.window_started_at = now
            otp.send_count = 0

        if otp.send_count >= 5:
            return None, 'send_limit'

        code = generate_otp()

        otp.challenge_id = uuid.uuid4()
        otp.email = user.email
        otp.code_hash = hash_otp(otp.challenge_id, code)
        otp.expires_at = now + timedelta(minutes=5)
        otp.last_sent_at = now
        otp.attempts = 0
        otp.send_count += 1
        otp.is_used = False

        otp.save()

    if not send_otp_email(user.email, code):

        LoginOTP.objects.filter(
            user=user,
            challenge_id=otp.challenge_id
        ).update(
            is_used=True,
            code_hash=''
        )

        return None, 'send_failed'

    return str(otp.challenge_id), None


def verify_login_otp(user, challenge_id, code):

    if not isinstance(code, str):
        return 'invalid_code'

    if len(code) != 6 or not code.isascii() or not code.isdigit():
        return 'invalid_code'

    with transaction.atomic():

        otp = LoginOTP.objects.select_for_update().filter(
            user=user,
            challenge_id=challenge_id,
            is_used=False
        ).first()

        if not otp or not user.is_active or otp.email != user.email:
            return 'invalid_session'

        if otp.expires_at <= timezone.now():
            return 'expired'

        if otp.attempts >= 5:
            return 'attempt_limit'

        expected_hash = hash_otp(otp.challenge_id, code)

        if not secrets.compare_digest(
            otp.code_hash,
            expected_hash
        ):

            LoginOTP.objects.filter(
                pk=otp.pk,
                challenge_id=challenge_id,
                is_used=False,
                attempts__lt=5
            ).update(attempts=F('attempts') + 1)

            return 'invalid_code'

        updated = LoginOTP.objects.filter(
            pk=otp.pk,
            challenge_id=challenge_id,
            is_used=False,
            attempts__lt=5
        ).update(
            is_used=True,
            code_hash=''
        )

        if updated != 1:
            return 'invalid_session'

        return 'verified'
