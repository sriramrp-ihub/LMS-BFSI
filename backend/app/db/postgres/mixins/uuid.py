"""UUID v7 helpers and primary-key mixin placeholders."""

from __future__ import annotations

from dataclasses import dataclass, field
from random import getrandbits
from time import time_ns
from uuid import UUID


def generate_uuid_v7() -> UUID:
    timestamp_ms = time_ns() // 1_000_000
    timestamp_bits = timestamp_ms & ((1 << 48) - 1)
    rand_a = getrandbits(12)
    rand_b = getrandbits(62)
    value = (
        (timestamp_bits << 80)
        | (0x7 << 76)
        | (rand_a << 64)
        | (0x2 << 62)
        | rand_b
    )
    return UUID(int=value)


@dataclass(slots=True)
class UUIDPrimaryKey:
    id: UUID = field(default_factory=generate_uuid_v7)

