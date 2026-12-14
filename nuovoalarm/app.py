from __future__ import annotations

from datetime import datetime, time
from pathlib import Path
from queue import Queue, Empty
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from nuovoalarm.services.scheduler import AlarmScheduler
from nuovoalarm.services.audio import AudioController
from nuovoalarm.storage.database import Database

APP_NAME = "NuovoAlarm 1.1 – Medication Station Edition"


class NuovoAlarmApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("760x560")
        self.minsize(650, 480)
        self.configure(padx=14, pady=12)
        self.base_dir = Path(__file__).resolve().parent.parent
        self.db = Database(Path.home() / ".nuovoalarm" / "nuovoalarm.sqlite3")
        self.audio = AudioController()
        self.events: Queue = Queue()
        self.scheduler = AlarmScheduler(self.events)
        self.selected_sound = self.db.get_setting("selected_sound")
        self.alarm_ringing = False
        self._build_ui()
        self._restore_alarm()
        self._refresh_clock()
        self._poll_events()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 10))
        ttk.Label(header, text="NuovoAlarm", font=("TkDefaultFont", 22, "bold")).pack(side="left")
        ttk.Label(header, text="Medication Station Edition · Prototype", foreground="#64748b").pack(side="right", pady=8)

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True)
        self.home_tab = ttk.Frame(self.tabs, padding=18)
        self.alarm_tab = ttk.Frame(self.tabs, padding=18)
        self.med_tab = ttk.Frame(self.tabs, padding=18)
        self.history_tab = ttk.Frame(self.tabs, padding=18)
        self.settings_tab = ttk.Frame(self.tabs, padding=18)
        for frame, label in [(self.home_tab, "Home"), (self.alarm_tab, "Alarm Clock"),
                             (self.med_tab, "Medications"), (self.history_tab, "History"),
                             (self.settings_tab, "Settings")]:
            self.tabs.add(frame, text=label)
        self._build_home()
        self._build_alarm()
        self._build_medications()
        self._build_history()
        self._build_settings()

    def _build_home(self):
        ttk.Label(self.home_tab, text="Current time", font=("TkDefaultFont", 11)).pack(anchor="w")
        self.clock_label = ttk.Label(self.home_tab, text="--:--:--", font=("TkDefaultFont", 38, "bold"))
        self.clock_label.pack(anchor="w", pady=(0, 20))
        status = ttk.LabelFrame(self.home_tab, text="Medication status", padding=16)
        status.pack(fill="x", pady=8)
        ttk.Label(status, text="Medication tracking is being prepared.", font=("TkDefaultFont", 12, "bold")).pack(anchor="w")
        ttk.Label(status, text="No dose will be marked taken unless you explicitly confirm it.").pack(anchor="w", pady=(6, 0))
        alarm = ttk.LabelFrame(self.home_tab, text="Alarm status", padding=16)
        alarm.pack(fill="x", pady=8)
        self.home_alarm_label = ttk.Label(alarm, text="No alarm scheduled")
        self.home_alarm_label.pack(anchor="w")
        ttk.Button(self.home_tab, text="Open alarm clock", command=lambda: self.tabs.select(self.alarm_tab)).pack(anchor="w", pady=10)

    def _build_alarm(self):
        ttk.Label(self.alarm_tab, text="Set an alarm", font=("TkDefaultFont", 17, "bold")).pack(anchor="w", pady=(0, 14))
        form = ttk.Frame(self.alarm_tab)
        form.pack(anchor="w", fill="x")
        ttk.Label(form, text="Time (24-hour HH:mm:ss)").grid(row=0, column=0, sticky="w", padx=(0, 12), pady=6)
        self.time_var = tk.StringVar(value="08:00:00")
        ttk.Entry(form, textvariable=self.time_var, width=14).grid(row=0, column=1, sticky="w", pady=6)
        ttk.Label(form, text="Repeat").grid(row=1, column=0, sticky="w", padx=(0, 12), pady=6)
        self.recurrence_var = tk.StringVar(value="Once")
        self.recurrence_box = ttk.Combobox(
            form, textvariable=self.recurrence_var, state="readonly", width=18,
            values=("Once", "Daily", "Weekdays", "Weekends", "Selected days"))
        self.recurrence_box.grid(row=1, column=1, sticky="w", pady=6)
        self.recurrence_box.bind("<<ComboboxSelected>>", self._toggle_weekday_controls)
        self.weekday_frame = ttk.Frame(self.alarm_tab)
        self.weekday_vars = []
        for index, label in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
            var = tk.BooleanVar(value=index < 5)
            self.weekday_vars.append(var)
            ttk.Checkbutton(self.weekday_frame, text=label, variable=var).pack(side="left", padx=3)
        self.weekday_frame.pack(anchor="w", pady=(4, 8))
        self._toggle_weekday_controls()
        ttk.Button(form, text="Set alarm", command=self._set_alarm).grid(row=2, column=0, pady=10, sticky="w")
        ttk.Button(form, text="Cancel alarm", command=self._cancel_alarm).grid(row=2, column=1, pady=10, sticky="w")
        ttk.Button(form, text="Select WAV sound", command=self._select_sound).grid(row=3, column=0, pady=6, sticky="w")
        ttk.Button(form, text="Dismiss ringing alarm", command=self._dismiss_alarm).grid(row=3, column=1, pady=6, sticky="w")
        self.sound_label = ttk.Label(self.alarm_tab, text=self._sound_display())
        self.sound_label.pack(anchor="w", pady=10)
        self.alarm_status = ttk.Label(self.alarm_tab, text="No alarm scheduled", font=("TkDefaultFont", 11, "bold"))
        self.alarm_status.pack(anchor="w", pady=12)
        ttk.Label(self.alarm_tab, text="Repeating alarms use the Raspberry Pi's local clock. Missed occurrences are skipped; the app never replays a backlog after shutdown.",
                  wraplength=650).pack(anchor="w", pady=8)

    def _build_medications(self):
        ttk.Label(self.med_tab, text="Medication inventory", font=("TkDefaultFont", 17, "bold")).pack(anchor="w", pady=(0, 12))
        form = ttk.Frame(self.med_tab)
        form.pack(fill="x", pady=(0, 12))
        ttk.Label(form, text="Medication name").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Compartment label (optional)").grid(row=0, column=1, sticky="w", padx=8)
        self.med_name = tk.StringVar()
        self.med_compartment = tk.StringVar()
        ttk.Entry(form, textvariable=self.med_name, width=28).grid(row=1, column=0, sticky="w", pady=5)
        ttk.Entry(form, textvariable=self.med_compartment, width=24).grid(row=1, column=1, sticky="w", padx=8, pady=5)
        ttk.Button(form, text="Add medication", command=self._add_medication).grid(row=1, column=2, padx=8)
        self.med_tree = ttk.Treeview(self.med_tab, columns=("compartment", "status"), show="headings", height=12)
        self.med_tree.heading("compartment", text="Compartment")
        self.med_tree.heading("status", text="Status")
        self.med_tree.column("compartment", width=180)
        self.med_tree.column("status", width=100)
        self.med_tree.pack(fill="both", expand=True)
        ttk.Label(self.med_tab, text="Prototype note: this release stores medication names and compartment labels only. It does not calculate doses or direct dispensing.",
                  wraplength=680).pack(anchor="w", pady=10)
        self._refresh_medications()

    def _build_history(self):
        ttk.Label(self.history_tab, text="System event history", font=("TkDefaultFont", 17, "bold")).pack(anchor="w", pady=(0, 12))
        self.history_tree = ttk.Treeview(self.history_tab, columns=("severity", "time", "details"), show="headings")
        for col, title, width in [("severity", "Severity", 90), ("time", "Timestamp (UTC)", 210), ("details", "Details", 360)]:
            self.history_tree.heading(col, text=title)
            self.history_tree.column(col, width=width)
        self.history_tree.pack(fill="both", expand=True)
        ttk.Button(self.history_tab, text="Refresh", command=self._refresh_history).pack(anchor="e", pady=8)
        self._refresh_history()

    def _build_settings(self):
        ttk.Label(self.settings_tab, text="Settings", font=("TkDefaultFont", 17, "bold")).pack(anchor="w", pady=(0, 12))
        ttk.Label(self.settings_tab, text=f"Database: {self.db.path}", wraplength=680).pack(anchor="w", pady=5)
        ttk.Label(self.settings_tab, text="Hardware mode: desktop simulation (no GPIO access)").pack(anchor="w", pady=5)
        ttk.Label(self.settings_tab, text="Audio: Windows winsound or Linux/Raspberry Pi aplay").pack(anchor="w", pady=5)
        ttk.Label(self.settings_tab, text="The dashboard integration and physical dispenser controls are intentionally not enabled in this first release.",
                  wraplength=680).pack(anchor="w", pady=12)

    def _toggle_weekday_controls(self, _event=None):
        if not hasattr(self, "weekday_frame"):
            return
        if self.recurrence_var.get() == "Selected days":
            self.weekday_frame.pack(anchor="w", pady=(4, 8))
        else:
            self.weekday_frame.pack_forget()

    def _recurrence_settings(self):
        label = self.recurrence_var.get()
        recurrence = {
            "Once": "once", "Daily": "daily", "Weekdays": "weekdays",
            "Weekends": "weekends", "Selected days": "selected"
        }[label]
        weekdays = tuple(i for i, var in enumerate(self.weekday_vars) if var.get())
        if recurrence == "selected" and not weekdays:
            raise ValueError("Select at least one day for this repeating alarm.")
        return recurrence, weekdays

    def _sound_display(self):
        return f"Selected sound: {self.selected_sound}" if self.selected_sound else "Selected sound: none (system alert only)"

    def _select_sound(self):
        path = filedialog.askopenfilename(title="Select alarm WAV", filetypes=[("WAV audio", "*.wav"), ("All files", "*.*")])
        if path:
            self.selected_sound = path
            self.db.set_setting("selected_sound", path)
            self.sound_label.configure(text=self._sound_display())
            self.db.add_event("SOUND_SELECTED", Path(path).name)
            self._refresh_history()

    def _set_alarm(self):
        try:
            parsed = time.fromisoformat(self.time_var.get().strip())
            if parsed.tzinfo is not None:
                raise ValueError
            recurrence, weekdays = self._recurrence_settings()
            now = datetime.now().astimezone()
            target = self.scheduler.next_occurrence(parsed, now, recurrence, weekdays)
            self.scheduler.set_alarm(target, recurrence, weekdays)
            self.db.set_setting("alarm_target", target.isoformat())
            self.db.set_setting("alarm_time", parsed.isoformat())
            self.db.set_setting("alarm_recurrence", recurrence)
            self.db.set_setting("alarm_weekdays", ",".join(map(str, weekdays)))
            self.db.set_setting("alarm_sound", self.selected_sound or "")
            self.db.add_event("ALARM_SCHEDULED", f"{target.isoformat()} | recurrence={recurrence} | weekdays={weekdays}")
            self._update_alarm_status()
        except ValueError as exc:
            messagebox.showerror("Invalid alarm", str(exc) or "Enter a valid time in HH:mm:ss format.")

    def _restore_alarm(self):
        raw = self.db.get_setting("alarm_target")
        if not raw:
            return
        try:
            target = datetime.fromisoformat(raw)
            now = datetime.now().astimezone()
            recurrence = self.db.get_setting("alarm_recurrence") or "once"
            weekdays_raw = self.db.get_setting("alarm_weekdays") or ""
            weekdays = tuple(int(x) for x in weekdays_raw.split(",") if x != "")
            if target.tzinfo is None:
                target = target.astimezone()
            if target <= now and recurrence != "once":
                stored_time = time.fromisoformat(self.db.get_setting("alarm_time") or target.time().isoformat())
                target = self.scheduler.next_occurrence(stored_time, now, recurrence, weekdays)
                self.db.add_event("RECURRING_ALARM_MISSED_WHILE_OFFLINE", raw, "WARNING")
                self.db.set_setting("alarm_target", target.isoformat())
            elif target <= now:
                self.db.add_event("ALARM_EXPIRED_DURING_SHUTDOWN", target.isoformat(), "WARNING")
                self.db.set_setting("alarm_target", None)
                return
            self.scheduler.set_alarm(target, recurrence, weekdays)
            self.recurrence_var.set({
                "once": "Once", "daily": "Daily", "weekdays": "Weekdays",
                "weekends": "Weekends", "selected": "Selected days"
            }[recurrence])
            for index, var in enumerate(self.weekday_vars):
                var.set(index in weekdays)
            self._toggle_weekday_controls()
            stored_time = self.db.get_setting("alarm_time")
            if stored_time:
                self.time_var.set(stored_time)
            self.db.add_event("ALARM_RESTORED", f"{target.isoformat()} | recurrence={recurrence}")
        except (ValueError, KeyError):
            self.db.add_event("INVALID_STORED_ALARM", raw, "WARNING")
            self.db.set_setting("alarm_target", None)
        self._update_alarm_status()

    def _cancel_alarm(self):
        self.scheduler.cancel()
        self.audio.stop()
        self.alarm_ringing = False
        self.db.set_setting("alarm_target", None)
        self.db.set_setting("alarm_time", None)
        self.db.set_setting("alarm_recurrence", None)
        self.db.set_setting("alarm_weekdays", None)
        self.db.add_event("ALARM_CANCELLED")
        self._update_alarm_status()

    def _dismiss_alarm(self):
        self.audio.stop()
        was_ringing = self.alarm_ringing
        self.alarm_ringing = False
        if was_ringing:
            self.db.add_event("ALARM_DISMISSED")
        self._update_alarm_status()

    def _update_alarm_status(self):
        target = self.scheduler.target
        if self.alarm_ringing:
            text = "ALARM RINGING — dismiss when ready"
        elif target:
            repeat_label = {
                "once": "Once", "daily": "Daily", "weekdays": "Weekdays",
                "weekends": "Weekends", "selected": "Selected days"
            }.get(self.scheduler.recurrence, "Once")
            text = f"{repeat_label} alarm: {target.astimezone().strftime('%Y-%m-%d %H:%M:%S %Z')}"
        else:
            text = "No alarm scheduled"
        self.alarm_status.configure(text=text)
        self.home_alarm_label.configure(text=text)

    def _poll_events(self):
        try:
            while True:
                event, target = self.events.get_nowait()
                if event == "ring":
                    self.alarm_ringing = True
                    next_target = self.scheduler.target
                    self.db.set_setting("alarm_target", next_target.isoformat() if next_target else None)
                    self.db.add_event("ALARM_TRIGGERED", target.isoformat(), "WARNING")
                    self.bell()
                    if self.selected_sound:
                        try:
                            self.audio.play_loop(self.selected_sound)
                        except Exception as exc:
                            self.db.add_event("AUDIO_PLAYBACK_FAILED", str(exc), "WARNING")
                            messagebox.showwarning("Audio playback unavailable", str(exc))
                    self._update_alarm_status()
                    self.tabs.select(self.alarm_tab)
        except Empty:
            pass
        self.after(150, self._poll_events)

    def _refresh_clock(self):
        self.clock_label.configure(text=datetime.now().astimezone().strftime("%H:%M:%S"))
        self.after(1000, self._refresh_clock)

    def _add_medication(self):
        name = self.med_name.get().strip()
        compartment = self.med_compartment.get().strip() or None
        if not name:
            messagebox.showerror("Medication name required", "Enter a medication name.")
            return
        self.db.add_medication(name, compartment)
        self.db.add_event("MEDICATION_ADDED", f"{name} | compartment={compartment or 'unassigned'}")
        self.med_name.set("")
        self.med_compartment.set("")
        self._refresh_medications()
        self._refresh_history()

    def _refresh_medications(self):
        if not hasattr(self, "med_tree"):
            return
        for item in self.med_tree.get_children():
            self.med_tree.delete(item)
        for row in self.db.list_medications():
            self.med_tree.insert("", "end", values=(row["compartment"] or "—", "Active"), text=row["name"])
        # Show medication name as the first visible column by configuring the tree.
        self.med_tree.configure(show="tree headings")
        self.med_tree.heading("#0", text="Medication")
        self.med_tree.column("#0", width=260)

    def _refresh_history(self):
        if not hasattr(self, "history_tree"):
            return
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        for row in self.db.recent_events():
            self.history_tree.insert("", "end", values=(row["severity"], row["timestamp_utc"],
                                                          f"{row['event_type']}: {row['details'] or ''}"))

    def _on_close(self):
        self.audio.stop()
        self.scheduler.shutdown()
        self.destroy()
