import secrets
import uuid
import requests
import base64
import logging

from email.message import EmailMessage
from email.headerregistry import Address
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import LoginOTP


def generate_otp():
    return f'{secrets.randbelow(1000000):06d}'

logger = logging.getLogger(__name__)


def otp_email_html(code):
    return f'''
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
            <p>Do not share your verification code.</p>
        </div>
    '''


def send_resend_email(email, code):
    response = requests.post(
        'https://api.resend.com/emails',
        headers={
            'Authorization': f'Bearer {settings.RESEND_API_KEY}',
            'Content-Type': 'application/json',
        },
        json={
            'from': f'BAYYINAH <{settings.RESEND_FROM_EMAIL}>',
            'to': [email],
            'subject': 'BAYYINAH | Verification Code',
            'html': otp_email_html(code),
        },
        timeout=10
    )

    if response.status_code != 200:
        logger.warning('Resend API status: %s', response.status_code)

    return response.status_code == 200


def send_gmail_email(email, code):
    if not all([
        settings.GMAIL_CLIENT_ID,
        settings.GMAIL_CLIENT_SECRET,
        settings.GMAIL_REFRESH_TOKEN,
        settings.GMAIL_FROM_EMAIL,
    ]):
        logger.warning('Gmail credentials are missing.')
        return False

    token_response = requests.post(
        'https://oauth2.googleapis.com/token',
        data={
            'client_id': settings.GMAIL_CLIENT_ID,
            'client_secret': settings.GMAIL_CLIENT_SECRET,
            'refresh_token': settings.GMAIL_REFRESH_TOKEN,
            'grant_type': 'refresh_token',
        },
        timeout=10
    )

    if not token_response.ok:
        logger.warning(
            'Gmail token request failed: %s',
            token_response.status_code
        )
        return False

    token_data = token_response.json()

    if not isinstance(token_data, dict):
        return False

    access_token = token_data.get('access_token')

    if not access_token:
        return False

    message = EmailMessage()
    message['From'] = Address(
        display_name='بيّــــــنة | BAYYINAH',
        addr_spec=settings.GMAIL_FROM_EMAIL
    )
    message['To'] = Address(addr_spec=email)
    message['Subject'] = 'BAYYINAH | Verification Code'

    message.set_content(
        f'رمز التحقق الخاص بك: {code}\n'
        'This code expires in 5 minutes.'
    )

    message.add_alternative(
        otp_email_html(code),
        subtype='html'
    )

    encoded_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode('ascii')

    response = requests.post(
        'https://gmail.googleapis.com/gmail/v1/users/me/messages/send',
        headers={
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
        },
        json={'raw': encoded_message},
        timeout=10
    )

    if response.status_code != 200:
        logger.warning('Gmail API status: %s', response.status_code)

    return response.status_code == 200

def send_otp_email(email, code):
    provider = settings.EMAIL_PROVIDER

    if provider == 'console' or (
        provider == 'resend' and not settings.RESEND_API_KEY
    ):
        if settings.DEBUG:
            print(f'[LOCAL DEMO] Login OTP: {code}')
            return True

        return False

    try:
        if provider == 'gmail':
            return send_gmail_email(email, code)

        if provider == 'resend':
            return send_resend_email(email, code)

    except (requests.RequestException, ValueError, TypeError):
        logger.warning('OTP email delivery failed.')
        return False

    return False


def hash_otp(challenge_id,code):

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
