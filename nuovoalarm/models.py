from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Alarm:
    target: datetime
    sound_path: str | None = None


@dataclass(frozen=True)
class Medication:
    medication_id: int
    name: str
    compartment: str | None
    active: bool
