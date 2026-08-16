import json
import os
import time
from dataclasses import dataclass
from email.message import Message
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass
class InfraiError(Exception):
    code: str
    detail: dict[str, Any]
    status_code: int

    def __str__(self) -> str:
        return f"{self.code}: {self.detail}"


class InfraiEmail:
    base_url = "https://api.infrai.cc"

    def __init__(self, api_key: str | None = None, max_retries: int = 3) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.max_retries = max_retries

    def send_verification(
        self, *, to: str, subject: str, html: str, idempotency_key: str
    ) -> str:
        payload = {"to": to, "subject": subject, "html": html}
        data = self._request(
            method="POST",
            path="/v1/email/send",
            payload=payload,
            idempotency_key=idempotency_key,
        )
        return str(data["message_id"])

    def _request(
        self,
        *,
        method: str,
        path: str,
        payload: dict[str, Any],
        idempotency_key: str,
    ) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        for attempt in range(self.max_retries + 1):
            request = Request(
                f"{self.base_url}{path}",
                data=body,
                method=method,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "Idempotency-Key": idempotency_key,
                },
            )
            try:
                with urlopen(request, timeout=10) as response:
                    status = response.status
                    headers = response.headers
                    raw = response.read()
            except HTTPError as exc:
                status = exc.code
                headers = exc.headers
                raw = exc.read()
            except URLError as exc:
                raise ConnectionError("Could not reach the email service") from exc

            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if status == 429 and attempt < self.max_retries:
                    time.sleep(self._retry_delay(headers, attempt))
                    continue
                raise InfraiError(
                    code=str(error.get("code", "EMAIL_REJECTED")),
                    detail=error,
                    status_code=status,
                )
            if status >= 500:
                raise ConnectionError("Email service request could not be completed")
            return dict(envelope["data"])
        raise RuntimeError("Retry loop ended unexpectedly")

    @staticmethod
    def _retry_delay(headers: Message, attempt: int) -> float:
        retry_after = headers.get("Retry-After")
        if retry_after:
            try:
                return max(0.0, float(retry_after))
            except ValueError:
                pass
        return float(2**attempt)
