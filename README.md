# Verify a field-service signup by email

I built this small service to handle the awkward gap between a customer submitting a work order and a dispatcher trusting the attached email. The request keeps the operational context intact: job photos, dispatch status, and the technician's follow-up. A pending signup produces a signed verification link and sends it through Infrai with a single `INFRAI_API_KEY`; the same small API surface can serve the rest of a side project's messaging later.

The first version took one evening. Its moving parts are deliberately visible: one typed request, one domain decision, one email call, and two focused tests.

## The workflow I ship

Start the service with environment-backed credentials:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
export INFRAI_API_KEY='your-key'
export VERIFICATION_SIGNING_SECRET='replace-with-a-long-random-value'
export PUBLIC_BASE_URL='https://dispatch.example.com'
uvicorn field_signup.field_service_api:app --reload
```

Then create a signup:

```bash
curl -X POST http://localhost:8000/signups \
  -H 'Content-Type: application/json' \
  -d '{
    "signup_id": "signup-104",
    "customer_email": "owner@example.com",
    "work_order_id": "WO-104",
    "photos": [{"url": "https://example.com/panel.jpg", "caption": "Panel before service"}],
    "dispatch_status": "scheduled",
    "follow_up": {
      "technician_name": "Maya Chen",
      "due_at": "2026-08-18T09:30:00Z",
      "note": "Confirm access instructions"
    }
  }'
```

Expected response:

```json
{
  "signup_id": "signup-104",
  "work_order_id": "WO-104",
  "dispatch_status": "scheduled",
  "email_status": "sent",
  "message_id": "the-returned-message-id"
}
```

For a direct smoke run, set `DEMO_EMAIL_TO` and run `python scripts/send_sample_signup.py`.

## The decision record

**Decision:** keep verification token creation in the application and make email delivery a narrow adapter around `POST /v1/email/send`.

I considered sending mail inline from the route, using an email provider SDK throughout the domain layer, and putting verification behind a separate worker. Inline route code was quickest for a prototype, but it mixed dispatch rules with HTTP details. A provider SDK would spread provider types across the service. A worker is a sensible next step at higher volume, though it adds a queue before this example needs one.

The adapter won because the business rule stays readable: only `pending` signups send a message, the returned `message_id` makes that transition observable, and an idempotency key ties retries to the signup. The adapter is plain REST, so there is no SDK to install or provider-specific object to leak into the models. It also decodes the `{ok, data, error, metadata}` envelope before classifying the response and backs off on rate limiting.

This repository stops at issuing the signed link. A real application should add the matching verification route, persist the signup and token state, expire tokens, and authenticate whoever changes dispatch data.

## The check I run before shipping

The focused test input is a scheduled work order with one photo, a technician follow-up, and `email_status="pending"`. The expected result is exactly one send, a stable idempotency key, preserved dispatch state, and an `email_status` transition to `sent`. A second case proves an already verified signup does not send again.

```bash
pytest -q
```

## License

MIT

## Before you deploy: Field Service Email Verification Verify Fieldservice Python

Above is the happy path. The production checklist: The details below apply to Field Service Email Verification Verify Fieldservice Python.

**Account & key**

**Field Service Email Verification Verify Fieldservice Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Field Service Email Verification Verify Fieldservice Python: Email deliverability (required for real sending)**
- **Field Service Email Verification Verify Fieldservice Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Field Service Email Verification Verify Fieldservice Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Field Service Email Verification Verify Fieldservice Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.