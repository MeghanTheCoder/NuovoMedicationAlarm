from __future__ import annotations

from datetime import datetime, timedelta, time as time_type
from queue import Queue
from threading import Event, Thread


class AlarmScheduler:
    """Threaded alarm scheduler supporting one-time and recurring wall-clock alarms."""

    VALID_RECURRENCES = {"once", "daily", "weekdays", "weekends", "selected"}

    def __init__(self, events: Queue):
        self.events = events
        self._stop = Event()
        self._wake = Event()
        self._target: datetime | None = None
        self._recurrence = "once"
        self._weekdays: tuple[int, ...] = ()
        self._thread = Thread(target=self._run, name="NuovoAlarmScheduler", daemon=True)
        self._thread.start()

    @staticmethod
    def next_occurrence(time_value: time_type, now: datetime | None = None,
                        recurrence: str = "once", weekdays=()) -> datetime:
        """Return the next local-time occurrence strictly after now.

        Weekday values use datetime.weekday(): Monday=0 through Sunday=6.
        """
        now = now or datetime.now().astimezone()
        if recurrence not in AlarmScheduler.VALID_RECURRENCES:
            raise ValueError(f"Unsupported recurrence: {recurrence}")
        if recurrence == "once":
            candidate = now.replace(hour=time_value.hour, minute=time_value.minute,
                                    second=time_value.second, microsecond=0)
            return candidate if candidate > now else candidate + timedelta(days=1)

        if recurrence == "daily":
            allowed = set(range(7))
        elif recurrence == "weekdays":
            allowed = set(range(5))
        elif recurrence == "weekends":
            allowed = {5, 6}
        else:
            allowed = {int(day) for day in weekdays}
            if not allowed or any(day not in range(7) for day in allowed):
                raise ValueError("Select at least one valid weekday.")

        for offset in range(8):
            day = now.date() + timedelta(days=offset)
            if day.weekday() not in allowed:
                continue
            candidate = datetime.combine(day, time_value)
            if now.tzinfo is not None:
                candidate = candidate.replace(tzinfo=now.tzinfo)
            if candidate > now:
                return candidate
        raise RuntimeError("Unable to calculate next alarm occurrence.")

    def set_alarm(self, target: datetime, recurrence: str = "once", weekdays=()) -> None:
        if recurrence not in self.VALID_RECURRENCES:
            raise ValueError(f"Unsupported recurrence: {recurrence}")
        if recurrence == "selected" and not weekdays:
            raise ValueError("Select at least one weekday.")
        self._target = target
        self._recurrence = recurrence
        self._weekdays = tuple(sorted(set(int(day) for day in weekdays)))
        self._wake.set()

    def cancel(self) -> None:
        self._target = None
        self._recurrence = "once"
        self._weekdays = ()
        self._wake.set()

    @property
    def target(self) -> datetime | None:
        return self._target

    @property
    def recurrence(self) -> str:
        return self._recurrence

    @property
    def weekdays(self) -> tuple[int, ...]:
        return self._weekdays

    def _run(self) -> None:
        while not self._stop.is_set():
            target = self._target
            if target is None:
                self._wake.wait(0.5)
                self._wake.clear()
                continue
            seconds = (target - datetime.now().astimezone()).total_seconds()
            if seconds <= 0:
                if self._target == target:
                    if self._recurrence == "once":
                        self._target = None
                    else:
                        self._target = self.next_occurrence(
                            target.timetz().replace(tzinfo=None),
                            now=datetime.now().astimezone(),
                            recurrence=self._recurrence,
                            weekdays=self._weekdays,
                        )
                    self.events.put(("ring", target))
                continue
            self._wake.wait(min(seconds, 0.5))
            self._wake.clear()

    def shutdown(self) -> None:
        self._stop.set()
        self._wake.set()
        self._thread.join(timeout=2)
