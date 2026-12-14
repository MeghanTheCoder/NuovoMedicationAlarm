from __future__ import annotations

import platform
import shutil
import subprocess
import threading


class AudioController:
    """Looping WAV playback adapter for Windows and Linux/Raspberry Pi."""

    def __init__(self):
        self._process: subprocess.Popen | None = None
        self._stop_event = threading.Event()
        self._worker: threading.Thread | None = None
        self._lock = threading.Lock()

    def play_loop(self, path: str) -> None:
        self.stop()
        if not path:
            raise ValueError("Select a WAV file before starting the alarm.")

        if platform.system() == "Windows":
            import winsound
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
            return

        player = shutil.which("aplay")
        if not player:
            raise RuntimeError("WAV playback needs 'aplay' on Linux. Install ALSA utilities.")

        self._stop_event.clear()

        def playback_worker() -> None:
            while not self._stop_event.is_set():
                try:
                    process = subprocess.Popen(
                        [player, "--quiet", path],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    with self._lock:
                        self._process = process
                    while process.poll() is None and not self._stop_event.wait(0.1):
                        pass
                    if process.poll() is None:
                        process.terminate()
                        try:
                            process.wait(timeout=1)
                        except subprocess.TimeoutExpired:
                            process.kill()
                    with self._lock:
                        if self._process is process:
                            self._process = None
                except OSError:
                    break

        self._worker = threading.Thread(target=playback_worker, name="NuovoAlarmAudio", daemon=True)
        self._worker.start()

    def stop(self) -> None:
        if platform.system() == "Windows":
            try:
                import winsound
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

        self._stop_event.set()
        with self._lock:
            process = self._process
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.kill()
        worker = self._worker
        if worker and worker.is_alive() and worker is not threading.current_thread():
            worker.join(timeout=1)
        with self._lock:
            self._process = None
        self._worker = None
