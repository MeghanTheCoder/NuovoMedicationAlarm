# NuovoAlarm — Development Milestones

This document tracks development milestones, release objectives, and the long-term roadmap for NuovoAlarm.

## Release History

### v1.0.0 — Initial Python Migration
**Status:** Completed

- Migrated the original Java Swing alarm clock into Python.
- Introduced a Tkinter-based graphical interface.
- Implemented basic alarm scheduling.
- Added audio alarm playback.
- Introduced local SQLite storage.
- Established the initial application architecture.

### v1.1.0 — Recurring Alarms
**Status:** Released

- Added one-time alarms.
- Added daily recurring alarms.
- Added weekday recurrence.
- Added weekend recurrence.
- Added individually selected weekdays.
- Persisted recurrence configurations.
- Implemented restart recovery.
- Prevented missed alarms from replaying as a backlog.
- Added and verified unit tests.
- Tested functionality on Windows.

## Planned Development

### v1.2.0 — Medication Management
**Status:** Planned

Objectives:
- Implement medication inventory management.
- Add medication schedule configuration.
- Introduce scheduled dose records.
- Add manual dose acknowledgment and confirmation workflows.
- Distinguish alarm acknowledgment from medication confirmation.
- Record medication-related events in SQLite.
- Add historical medication activity views.

### v1.3.0 — History and Monitoring
**Status:** Planned

Objectives:
- Expand event history.
- Introduce structured application logging.
- Develop monitoring data collection.
- Prepare a read-only Prometheus metrics exporter.
- Establish Grafana dashboards.
- Preserve SQLite as the authoritative application database.

### v1.4.0 — Raspberry Pi Deployment
**Status:** Planned

Objectives:
- Validate application operation on Raspberry Pi.
- Verify startup and shutdown behavior.
- Test audio output and system recovery.
- Evaluate display and touchscreen compatibility.
- Implement hardware abstraction interfaces.
- Validate operation during network outages.

### v2.0.0 — Hardware Integration
**Status:** Future / Research

Objectives:
- Evaluate centralized dispenser enclosure design.
- Develop hardware integration interfaces.
- Implement explicit authorization and safety interlocks.
- Test hardware fault handling.
- Validate recovery behavior after power loss.
- Complete extensive software and hardware testing before enabling physical dispensing.

**Safety boundary:** Hardware dispensing remains disabled during prototype development. Grafana is monitoring-only and must never authorize dispensing. Medication confirmation is manually entered and represents user-reported confirmation, not verified ingestion.

## Development Principles

1. SQLite remains the authoritative application data store.
2. Grafana is read-only monitoring infrastructure.
3. Alarm acknowledgment and medication confirmation are separate events.
4. Missed alarms must never trigger automatic catch-up dispensing.
5. Application restarts must not cause duplicate dispensing.
6. Medication schedules are user-entered and must follow independently verified instructions.
7. Hardware failures must not prevent safe access to medication.
8. All releases should include appropriate testing and documentation.

---

*This roadmap is subject to revision as development and testing progress.*
