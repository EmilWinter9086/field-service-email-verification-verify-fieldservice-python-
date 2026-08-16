from field_signup.models import EmailStatus, FieldServiceSignup
from field_signup.signup_service import SignupService


class RecordingSender:
    def __init__(self) -> None:
        self.calls: list[dict[str, str]] = []

    def send_verification(
        self, *, to: str, subject: str, html: str, idempotency_key: str
    ) -> str:
        self.calls.append(
            {
                "to": to,
                "subject": subject,
                "html": html,
                "idempotency_key": idempotency_key,
            }
        )
        return "msg_test_104"


def signup(email_status: EmailStatus = EmailStatus.PENDING) -> FieldServiceSignup:
    return FieldServiceSignup.model_validate(
        {
            "signup_id": "signup-104",
            "customer_email": "owner@example.com",
            "work_order_id": "WO-104",
            "photos": [
                {
                    "url": "https://example.com/panel.jpg",
                    "caption": "Panel before service",
                }
            ],
            "dispatch_status": "scheduled",
            "follow_up": {
                "technician_name": "Maya Chen",
                "due_at": "2026-08-18T09:30:00Z",
                "note": "Confirm access instructions",
            },
            "email_status": email_status,
        }
    )


def test_pending_signup_sends_one_verification_and_preserves_dispatch_state() -> None:
    sender = RecordingSender()
    service = SignupService(sender, "test-secret", "https://dispatch.example.com")

    result = service.register(signup())

    assert result.email_status == EmailStatus.SENT
    assert result.dispatch_status == "scheduled"
    assert result.message_id == "msg_test_104"
    assert len(sender.calls) == 1
    assert sender.calls[0]["idempotency_key"] == "signup-verification-signup-104"
    assert "/verify-email?" in sender.calls[0]["html"]


def test_verified_signup_does_not_send_another_message() -> None:
    sender = RecordingSender()
    service = SignupService(sender, "test-secret", "https://dispatch.example.com")

    result = service.register(signup(EmailStatus.VERIFIED))

    assert result.email_status == EmailStatus.VERIFIED
    assert result.message_id is None
    assert sender.calls == []
