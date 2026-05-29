"""Email adapter contracts for auth verification and reset flows."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(slots=True)
class EmailMessage:
    to_address: str
    subject: str
    body: str
    template_name: str
    metadata: dict[str, object] = field(default_factory=dict)


class EmailAdapter(Protocol):
    def send_verification_email(self, to_address: str, token: str, expires_in_minutes: int) -> None: ...
    def send_password_reset_email(self, to_address: str, token: str, expires_in_minutes: int) -> None: ...


@dataclass(slots=True)
class RecordingEmailAdapter:
    messages: list[EmailMessage] = field(default_factory=list)

    def send_verification_email(self, to_address: str, token: str, expires_in_minutes: int) -> None:
        self.messages.append(
            EmailMessage(
                to_address=to_address,
                subject="Verify your email",
                body=f"Verification token: {token}",
                template_name="verification_email",
                metadata={"expires_in_minutes": expires_in_minutes},
            )
        )

    def send_password_reset_email(self, to_address: str, token: str, expires_in_minutes: int) -> None:
        self.messages.append(
            EmailMessage(
                to_address=to_address,
                subject="Reset your password",
                body=f"Reset token: {token}",
                template_name="reset_email",
                metadata={"expires_in_minutes": expires_in_minutes},
            )
        )


class NullEmailAdapter:
    def send_verification_email(self, to_address: str, token: str, expires_in_minutes: int) -> None:
        return None

    def send_password_reset_email(self, to_address: str, token: str, expires_in_minutes: int) -> None:
        return None
