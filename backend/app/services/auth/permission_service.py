"""Permission and role checks."""

from __future__ import annotations

from app.domain.auth.enums import Role
from app.repositories.auth import AuthRepository


class PermissionService:
    def __init__(self, repository: AuthRepository):
        self.repository = repository

    def is_admin(self, role: str) -> bool:
        return role == Role.ADMIN.value

    def list_permissions_for_role(self, role: str) -> list[str]:
        return [permission.name for permission in self.repository.list_permissions_for_role(role)]

    def has_permission(self, role: str, permission_name: str) -> bool:
        return permission_name in self.list_permissions_for_role(role)
