from enum import StrEnum

from pydantic import BaseModel, EmailStr, Field, HttpUrl


class DispatchStatus(StrEnum):
    UNASSIGNED = "unassigned"
    SCHEDULED = "scheduled"
    EN_ROUTE = "en_route"


class EmailStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    VERIFIED = "verified"


class WorkOrderPhoto(BaseModel):
    url: HttpUrl
    caption: str = Field(min_length=1, max_length=160)


class TechnicianFollowUp(BaseModel):
    technician_name: str = Field(min_length=1, max_length=80)
    due_at: str = Field(min_length=1)
    note: str = Field(min_length=1, max_length=500)


class FieldServiceSignup(BaseModel):
    signup_id: str = Field(min_length=1, max_length=80)
    customer_email: EmailStr
    work_order_id: str = Field(min_length=1, max_length=80)
    photos: list[WorkOrderPhoto] = Field(min_length=1)
    dispatch_status: DispatchStatus
    follow_up: TechnicianFollowUp
    email_status: EmailStatus = EmailStatus.PENDING


class SignupResult(BaseModel):
    signup_id: str
    work_order_id: str
    dispatch_status: DispatchStatus
    email_status: EmailStatus
    message_id: str | None
