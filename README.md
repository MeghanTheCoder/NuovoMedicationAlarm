# NuovoAlarm 1.1 – Medication Station Edition

Python/Tkinter migration prototype of the uploaded NuovoAlarm Java application. The original Java source is not modified.

## Current scope

- Digital clock and tabbed Tkinter interface.
- Alarm scheduling at a local wall-clock time with one-time, daily, weekdays, weekends, or individually selected weekdays recurrence.
- Repeating alarm rules and the next occurrence persist across application restarts.
- Selectable looping WAV alarm sound.
- Cancel and dismiss controls.
- SQLite persistence for selected sound, pending alarm, medication inventory, and system event history.
- Medication inventory stores a name and optional compartment label. Dose schedules, dose confirmation workflows, physical dispensing, GPIO, Prometheus, and Grafana are not implemented.
- Hardware is simulated; this is a desktop prototype, not a clinically validated medication dispenser.

## Requirements

- Python 3.10 or newer.
- Tkinter (usually included with desktop Python; on Debian/Raspberry Pi OS install `python3-tk` if needed).
- Linux/Raspberry Pi WAV playback uses `aplay` (`sudo apt install alsa-utils`). Windows uses the built-in `winsound` module.

No third-party Python packages are required.

## Run

From this directory:

```bash
python main.py
```

On Linux/Raspberry Pi OS, if Tkinter is missing:

```bash
sudo apt install python3-tk alsa-utils
```

The SQLite database is stored at `~/.nuovoalarm/nuovoalarm.sqlite3`.

## Repeat options

- **Once:** one occurrence; if today's time has passed, schedules tomorrow.
- **Daily:** every day.
- **Weekdays:** Monday through Friday.
- **Weekends:** Saturday and Sunday.
- **Selected days:** choose any combination of Monday through Sunday.

The app uses the host computer's local clock. If it is shut down during a recurring alarm, that missed occurrence is logged and skipped; the next future occurrence is scheduled. The app does not replay missed alarms as a backlog. A one-time alarm that expires while the app is shut down is logged and cleared.

## Test

```bash
python -m unittest discover -s tests -v
```

## Safety and behavior notes

- Alarm acknowledgment/dismissal is not medication confirmation.
- Medication entries in this version are labels only; the application does not calculate doses or control a dispensing mechanism.
- Keep the original Java repository and any real medication instructions separate from this experimental software.
