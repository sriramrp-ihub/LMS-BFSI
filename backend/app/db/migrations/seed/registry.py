"""Seed registry placeholder for migration-time seeding."""


class SeedRegistry:
    def __init__(self) -> None:
        self._entries: dict[str, object] = {}
