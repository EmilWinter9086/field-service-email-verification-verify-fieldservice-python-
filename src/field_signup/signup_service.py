import hashlib
import html
import hmac
from typing import Protocol
from urllib.parse import quote

from .models import EmailStatus, FieldServiceSignup, SignupResult


class VerificationSender(Protocol):
    def send_verification(
        self, *, to: str, subject: str, html: str, idempotency_key: str
    ) -> str:
        pass


class SignupService:
    def __init__(
        self, sender: VerificationSender, signing_secret: str, public_base_url: str
    ) -> None:
        self.sender = sender
        self.signing_secret = signing_secret.encode("utf-8")
        self.public_base_url = public_base_url.rstrip("/")

    def register(self, signup: FieldServiceSignup) -> SignupResult:
        message_id: str | None = None
        email_status = signup.email_status
        if email_status == EmailStatus.PENDING:
            link = self._verification_link(signup.signup_id, str(signup.customer_email))
            safe_link = html.escape(link, quote=True)
            message_id = self.sender.send_verification(
                to=str(signup.customer_email),
                subject=f"Verify email for work order {signup.work_order_id}",
                html=(
                    "<h1>Confirm your field-service signup</h1>"
                    f"<p>Your work order is {html.escape(signup.work_order_id)}.</p>"
                    f'<p><a href="{safe_link}">Verify email</a></p>'
                ),
                idempotency_key=f"signup-verification-{signup.signup_id}",
            )
            email_status = EmailStatus.SENT

        return SignupResult(
            signup_id=signup.signup_id,
            work_order_id=signup.work_order_id,
            dispatch_status=signup.dispatch_status,
            email_status=email_status,
            message_id=message_id,
        )

    def _verification_link(self, signup_id: str, email: str) -> str:
        payload = f"{signup_id}:{email}"
        signature = hmac.new(
            self.signing_secret, payload.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        return (
            f"{self.public_base_url}/verify-email?signup_id={quote(signup_id)}"
            f"&email={quote(email)}&signature={signature}"
        )
