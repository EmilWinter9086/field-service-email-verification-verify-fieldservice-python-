import json
import os

from field_signup.infrai_email import InfraiEmail
from field_signup.models import FieldServiceSignup
from field_signup.signup_service import SignupService


signup = FieldServiceSignup.model_validate(
    {
        "signup_id": "signup-demo-104",
        "customer_email": os.environ["DEMO_EMAIL_TO"],
        "work_order_id": "WO-104",
        "photos": [
            {
                "url": "https://example.com/work-orders/WO-104/panel.jpg",
                "caption": "Electrical panel before service",
            }
        ],
        "dispatch_status": "scheduled",
        "follow_up": {
            "technician_name": "Maya Chen",
            "due_at": "2026-08-18T09:30:00Z",
            "note": "Confirm access instructions before arrival",
        },
    }
)
service = SignupService(
    sender=InfraiEmail(),
    signing_secret=os.environ["VERIFICATION_SIGNING_SECRET"],
    public_base_url=os.environ.get("PUBLIC_BASE_URL", "http://localhost:8000"),
)
print(json.dumps(service.register(signup).model_dump(), indent=2))
