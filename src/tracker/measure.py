"""Measure waiting photos one eye at a time, by calling AutoMorph's own Python."""

from __future__ import annotations

import json
import subprocess
import threading
from pathlib import Path

from src.tracker.store import Store

ROOT = Path(__file__).resolve().parents[2]


def find_problem(automorph: Path, python: Path | None) -> str:
    """Why photos cannot be measured on this computer, or an empty string."""
    if python is None:
        return "AutoMorph's Python has not been set."
    if not python.is_file():
        return f"There is no Python at {python}."
    if not (automorph / "M2_lwnet_disc_cup").is_dir():
        return f"There is no copy of AutoMorph at {automorph}."
    return ""


class AutoMorph:
    """Keeps one AutoMorph process open, because loading it can take minutes.

    The process ends by itself when the tracker does, since its input is then closed.
    """

    def __init__(self, automorph: Path, python: Path, patience: float = 600):
        self.command = [str(python), "-m", "scripts.measure_photos",
                        "--automorph", str(automorph)]
        self.patience = patience            # seconds to wait for one answer
        self.process = None

    def start(self, extra: list[str]) -> bool:
        self.process = subprocess.Popen(
            [*self.command, *extra], cwd=ROOT, text=True, encoding="utf-8",
            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        return self.wait_for("#ready")

    def wait_for(self, answer: str) -> bool:
        """True once the process gives this answer, or False if it stopped or hung."""
        timer = threading.Timer(self.patience, self.process.kill)
        timer.start()
        try:
            return any(line.strip() == answer for line in self.process.stdout)
        finally:
            timer.cancel()

    def measure(self, photo: Path) -> bool:
        try:
            self.process.stdin.write(json.dumps(str(photo)) + "\n")
            self.process.stdin.flush()
        except OSError:
            return False
        return self.wait_for("#done")

    def __call__(self, photos: list[Path]) -> None:
        """Measure the photos. With none, only load the models."""
        # A second start uses the processor, in case the graphics card was the problem.
        for extra in ([], ["--device", "cpu"]):
            if self.process is None or self.process.poll() is not None:
                if not self.start(extra):
                    self.stop()
                    continue
            todo = [p for p in photos if not p.with_suffix(".json").exists()]
            if all(self.measure(photo) for photo in todo):
                return
            self.stop()

    def stop(self) -> None:
        if self.process is not None:
            self.process.kill()
            self.process.wait()
            self.process = None


class Measurer:
    """One background thread, so two uploads never use the graphics card together."""

    def __init__(self, store: Store, lock: threading.RLock, run):
        self.store, self.lock, self.run = store, lock, run
        self.wake = threading.Event()
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self) -> None:
        self.wake.wait()
        try:
            self.run([])                    # load the models before anyone needs them
        except (OSError, subprocess.SubprocessError) as error:
            print(f"Could not load the models: {error}", flush=True)
        while True:
            self.wake.wait()
            self.wake.clear()
            try:
                while self.measure_next_eye():
                    pass
            except Exception as error:      # the thread must live to measure the next photo
                print(f"Measuring stopped: {error}", flush=True)

    def measure_next_eye(self) -> bool:
        with self.lock:
            eye = next((e for e in self.store.eyes()
                        if any(v["state"] == "waiting" for v in e["visits"])), None)
        if eye is None:
            return False
        waiting = [v for v in eye["visits"] if v["state"] == "waiting"]
        folder = self.store.path(eye["id"])
        photos = {v["id"]: folder / v["file"] for v in waiting}
        try:
            self.run(list(photos.values()))
        except (OSError, subprocess.SubprocessError) as error:
            print(f"Measuring failed: {error}", flush=True)
        with self.lock:
            try:
                current = {v["id"] for v in self.store.get(eye["id"])["visits"]}
                for visit_id, photo in photos.items():
                    result = photo.with_suffix(".json")
                    if visit_id in current and result.exists():
                        try:
                            self.store.finish(eye["id"], visit_id,
                                              json.loads(result.read_text(encoding="utf-8")))
                        except Exception as error:  # keep measuring the other photos
                            print(f"Could not use {result}: {error}", flush=True)
                self.store.fail(eye["id"], list(photos))
            except KeyError:
                pass                       # the eye was deleted while it was being measured
        return True
