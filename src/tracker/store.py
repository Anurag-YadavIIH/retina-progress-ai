"""Keep each eye in its own folder on this computer: eye.json, the photos and the masks."""

from __future__ import annotations

import io
import json
import re
import secrets
import shutil
import time
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from src.tracker.outlines import close_up

FORMATS = {"JPEG": ".jpg", "PNG": ".png", "TIFF": ".tif"}
SMALLEST = 400
ID = re.compile(r"[0-9a-f]{12}\Z")


class BadInput(ValueError):
    """Something the person can put right. The message is shown to them."""


def check_photo(data: bytes) -> tuple[bytes, str]:
    """Return the photo and its extension, turned upright if its tags say it is rotated."""
    try:
        image = Image.open(io.BytesIO(data))
        kind = image.format
        image.load()
    except Exception as error:
        raise BadInput("That file could not be read as a photo.") from error
    if kind not in FORMATS:
        raise BadInput("Use a JPEG, PNG or TIFF photo.")
    if min(image.size) < SMALLEST:
        raise BadInput(f"That photo is too small. Each side needs at least {SMALLEST} pixels.")
    if image.getexif().get(0x0112, 1) != 1 or image.mode not in ("RGB", "L"):
        buffer = io.BytesIO()
        ImageOps.exif_transpose(image).convert("RGB").save(buffer, "PNG")
        return buffer.getvalue(), ".png"
    return data, FORMATS[kind]


def read_date(text: str) -> str:
    try:
        day = date.fromisoformat(text)
    except ValueError as error:
        raise BadInput("Enter the date of the visit.") from error
    if not date(1950, 1, 1) <= day <= date.today():
        raise BadInput("The visit date must not be in the future.")
    return day.isoformat()


def read_vision(text: str) -> float | None:
    if not text.strip():
        return None
    try:
        value = float(text.replace("\u2212", "-"))
    except ValueError as error:
        raise BadInput("The vision test result must be a number, such as -4.5.") from error
    if not -40 <= value <= 40:
        raise BadInput("The vision test result must be between -40 and 40 dB.")
    return value


class Store:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def path(self, eye_id: str) -> Path:
        if not ID.match(eye_id):
            raise KeyError(eye_id)
        return self.folder / eye_id

    def eyes(self) -> list[dict]:
        found = [self.get(p.parent.name) for p in self.folder.glob("*/eye.json")
                 if ID.match(p.parent.name)]
        return sorted(found, key=lambda e: e["name"].casefold())

    def get(self, eye_id: str) -> dict:
        try:
            eye = json.loads((self.path(eye_id) / "eye.json").read_text(encoding="utf-8"))
        except FileNotFoundError as error:
            raise KeyError(eye_id) from error
        dated = [v for v in eye["visits"] if v["date"]]
        if dated:
            start = min(date.fromisoformat(v["date"]) for v in dated)
            for visit in dated:
                visit["years"] = (date.fromisoformat(visit["date"]) - start).days / 365.25
        eye["visits"].sort(key=lambda v: v["years"])
        return eye

    def save(self, eye: dict) -> None:
        folder = self.path(eye["id"])
        part = folder / "eye.part"
        part.write_text(json.dumps(eye, indent=1), encoding="utf-8")
        for attempt in range(40):
            try:
                part.replace(folder / "eye.json")
                return
            except PermissionError:     # Windows refuses while another program reads the file
                if attempt == 39:
                    raise
                time.sleep(0.05)

    def create(self, name: str, side: str, vision_label: str = "Mean deviation",
               example: str = "") -> dict:
        name = " ".join(name.split())[:60]
        if not name:
            raise BadInput("Give the eye a name or code.")
        if side not in ("Right", "Left"):
            raise BadInput("Choose the right or left eye.")
        eye = {"id": secrets.token_hex(6), "name": name, "side": side,
               "vision_label": vision_label, "example": example, "visits": []}
        self.path(eye["id"]).mkdir()
        self.save(eye)
        return eye

    def add_visit(self, eye_id: str, photo: bytes, *, day: str = "", years: float = 0.0,
                  camera: str = "", vision: float | None = None) -> dict:
        eye = self.get(eye_id)
        if day and any(v["date"] == day for v in eye["visits"]):
            raise BadInput("This eye already has a visit on that date.")
        photo, extension = check_photo(photo)
        visit = {"id": secrets.token_hex(6), "date": day, "years": years,
                 "camera": " ".join(camera.split())[:80], "vision": vision,
                 "state": "waiting", "vcdr": None, "problem": "", "left_out": False,
                 "disc": "", "cup": ""}
        visit["file"] = visit["id"] + extension
        (self.path(eye_id) / visit["file"]).write_bytes(photo)
        eye["visits"].append(visit)
        self.save(eye)
        return visit

    def finish(self, eye_id: str, visit_id: str, result: dict) -> None:
        """Record a measurement and make the close-up."""
        eye = self.get(eye_id)
        visit = next(v for v in eye["visits"] if v["id"] == visit_id)
        folder = self.path(eye_id)
        saved = folder / f"{visit_id}.mask.png"
        mask = np.asarray(Image.open(saved)) if saved.exists() else None
        visit.update(close_up(folder / visit["file"], mask, result.get("crop"),
                              folder / f"{visit_id}.view.jpg"))
        visit.update(state="done", vcdr=result["vcdr"], problem=result["problem"])
        self.save(eye)

    def fail(self, eye_id: str, visit_ids: list[str]) -> None:
        eye = self.get(eye_id)
        for visit in eye["visits"]:
            if visit["id"] in visit_ids and visit["state"] == "waiting":
                visit["state"] = "failed"
        self.save(eye)

    def update_visit(self, eye_id: str, visit_id: str, **changes) -> None:
        eye = self.get(eye_id)
        visit = next((v for v in eye["visits"] if v["id"] == visit_id), None)
        if visit is None:
            raise KeyError(visit_id)
        visit.update(changes)
        self.save(eye)

    def delete_visit(self, eye_id: str, visit_id: str) -> None:
        eye = self.get(eye_id)
        kept = [v for v in eye["visits"] if v["id"] != visit_id]
        if len(kept) == len(eye["visits"]):
            raise KeyError(visit_id)
        eye["visits"] = kept
        self.save(eye)
        for path in self.path(eye_id).glob(f"{visit_id}.*"):
            path.unlink()

    def delete_eye(self, eye_id: str) -> None:
        self.get(eye_id)
        shutil.rmtree(self.path(eye_id))
