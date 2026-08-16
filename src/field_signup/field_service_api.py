import os

from fastapi import FastAPI, HTTPException

from .infrai_email import InfraiEmail, InfraiError
from .models import FieldServiceSignup, SignupResult
from .signup_service import SignupService

app = FastAPI(title="Field-service email verification")


def build_service() -> SignupService:
    return SignupService(
        sender=InfraiEmail(),
        signing_secret=os.environ["VERIFICATION_SIGNING_SECRET"],
        public_base_url=os.environ.get("PUBLIC_BASE_URL", "http://localhost:8000"),
    )


@app.post("/signups", response_model=SignupResult, status_code=201)
def create_signup(signup: FieldServiceSignup) -> SignupResult:
    try:
        return build_service().register(signup)
    except InfraiError as exc:
        caller_status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(
            status_code=caller_status,
            detail={"code": exc.code, "message": "Verification email was rejected"},
        ) from exc
    except (ConnectionError, KeyError) as exc:
        raise HTTPException(status_code=503, detail="Email delivery unavailable") from exc
