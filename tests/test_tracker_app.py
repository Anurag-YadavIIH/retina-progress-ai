import io
import json
import sys
import threading
import time

import numpy as np
import pytest
from PIL import Image

from src.grape.masks import cdr_from_mask
from src.tracker.app import create_app
from src.tracker.chart import chart, ticks
from src.tracker.measure import AutoMorph, find_problem
from src.tracker.outlines import close_up, markings, path_points
from src.tracker.store import BadInput, Store, check_photo, read_date, read_vision


def photo(size=(600, 600), kind="JPEG", **options):
    buffer = io.BytesIO()
    Image.new("RGB", size, (180, 90, 40)).save(buffer, kind, **options)
    return buffer.getvalue()


def disc_mask(cup, disc=100):
    """A 512 mask with a square disc and cup of known heights."""
    mask = np.zeros((512, 512), np.uint8)
    for size, value in ((disc, 1), (cup, 2)):
        start = 256 - size // 2
        mask[start:start + size, start:start + size] = value
    return mask


class FakeAutoMorph:
    """Writes the files the real step writes, with chosen cup heights in turn."""

    def __init__(self, *cups):
        self.cups = list(cups)

    def __call__(self, photos):
        for path in photos:
            cup = self.cups.pop(0)
            if cup is None:
                continue                        # as if the program crashed
            mask = disc_mask(cup)
            value, problem = cdr_from_mask(mask)
            Image.fromarray(mask).save(path.with_suffix(".mask.png"))
            path.with_suffix(".json").write_text(json.dumps(
                {"vcdr": None if np.isnan(value) else value, "problem": problem,
                 "crop": [0, 0, 600]}))


@pytest.fixture
def make(tmp_path):
    def build(*cups, **options):
        client = create_app(tmp_path, FakeAutoMorph(*cups), **options).test_client()
        client.post("/eyes", data={"name": "Eye <b>one</b>", "side": "Left"})
        store = Store(tmp_path / "eyes")
        return client, store, store.eyes()[0]["id"]
    return build


def add(client, eye_id, day, camera="A", **changes):
    data = {"photo": (io.BytesIO(photo()), "a.jpg"), "date": day, "camera": camera, **changes}
    page = client.post(f"/eyes/{eye_id}/visits", data=data, follow_redirects=True)
    for _ in range(200):
        if client.get(f"/eyes/{eye_id}/state").json["waiting"] == 0:
            return page.text
        time.sleep(0.02)
    raise AssertionError("still waiting")


def test_visits_are_measured_ordered_and_judged(make):
    client, store, eye_id = make(60, 50, 62)
    add(client, eye_id, "2023-01-10")
    add(client, eye_id, "2021-01-10")           # added later but earlier in time
    add(client, eye_id, "2024-01-10", vision="-4.5")
    assert [v["vcdr"] for v in store.get(eye_id)["visits"]] == [0.5, 0.6, 0.62]
    page = client.get(f"/eyes/{eye_id}").text
    assert "at two visits in a row" in page
    assert "<b>0.50</b> to <b>0.62</b>" in page and "+0.12" in page
    assert "Eye &lt;b&gt;one" in page and "<b>one</b>" not in page
    assert "at two visits in a row" in client.get(f"/eyes/{eye_id}/report").text
    assert "Beyond noise twice" in client.get("/").text


def test_leaving_a_visit_out_changes_the_answer(make):
    client, store, eye_id = make(50, 70)
    add(client, eye_id, "2021-01-10")
    add(client, eye_id, "2022-01-10")
    visit = store.get(eye_id)["visits"][1]["id"]
    assert "only at the latest visit" in client.get(f"/eyes/{eye_id}").text
    page = client.post(f"/eyes/{eye_id}/visits/{visit}/leave-out", follow_redirects=True).text
    assert "Two measured visits are needed" in page and "(left out)" in page
    page = client.post(f"/eyes/{eye_id}/visits/{visit}/use", follow_redirects=True).text
    assert "only at the latest visit" in page


def test_crash_and_missing_cup_are_shown_not_hidden(make):
    client, store, eye_id = make(None, 0, 50)
    add(client, eye_id, "2021-01-10")
    add(client, eye_id, "2022-01-10")
    page = client.get(f"/eyes/{eye_id}").text
    assert "Measuring failed" in page and "found no cup" in page
    first = store.get(eye_id)["visits"][0]["id"]
    client.post(f"/eyes/{eye_id}/visits/{first}/retry")
    for _ in range(200):
        if store.get(eye_id)["visits"][0]["state"] == "done":
            break
        time.sleep(0.02)
    assert store.get(eye_id)["visits"][0]["vcdr"] == 0.5


def test_bad_input_is_refused_with_a_reason(make):
    client, store, eye_id = make(50)
    assert "date of the visit" in add(client, eye_id, "")
    assert "future" in add(client, eye_id, "2999-01-01")
    assert "must be a number" in add(client, eye_id, "2021-01-10", vision="good")
    assert "could not be read" in add(client, eye_id, "2021-01-10",
                                      photo=(io.BytesIO(b"no"), "a.jpg"))
    assert store.get(eye_id)["visits"] == []
    add(client, eye_id, "2021-01-10")
    assert "already has a visit" in add(client, eye_id, "2021-01-10")


def test_without_automorph_no_photo_is_accepted(make):
    client, store, eye_id = make(setup_problem="AutoMorph is missing.")
    assert "AutoMorph is missing." in client.get(f"/eyes/{eye_id}").text
    assert "until AutoMorph is set up" in add(client, eye_id, "2021-01-10")
    assert store.get(eye_id)["visits"] == []


def test_delete_removes_the_files(make):
    client, store, eye_id = make(50, 50)
    add(client, eye_id, "2021-01-10")
    add(client, eye_id, "2022-01-10")
    first, second = store.get(eye_id)["visits"]
    client.post(f"/eyes/{eye_id}/visits/{first['id']}/delete")
    assert not list(store.path(eye_id).glob(f"{first['id']}*"))
    assert client.get(f"/eyes/{eye_id}/{second['id']}.jpg").status_code == 200
    client.post(f"/eyes/{eye_id}/delete")
    assert not store.path(eye_id).exists() and client.get(f"/eyes/{eye_id}").status_code == 404


def test_other_sites_cannot_reach_it(make):
    client, _, eye_id = make()
    assert client.get("/", headers={"Host": "evil.example"}).status_code == 403
    for headers in ({"Origin": "https://evil.example"}, {"Origin": "null"},
                    {"Sec-Fetch-Site": "cross-site"}):
        assert client.post(f"/eyes/{eye_id}/delete", headers=headers).status_code == 403
    assert client.post("/eyes", data={"name": "x", "side": "Left"},
                       headers={"Origin": "http://localhost"}).status_code == 302
    for path in ("/eyes/..%2f..", "/eyes/..", f"/eyes/{eye_id}/..%2feye.json.jpg"):
        assert client.get(path).status_code == 404


def test_deleting_an_eye_while_it_is_measured(tmp_path):
    started, go = threading.Event(), threading.Event()

    def slow(photos):
        started.set()
        go.wait(5)

    client = create_app(tmp_path, slow).test_client()
    client.post("/eyes", data={"name": "a", "side": "Left"})
    store = Store(tmp_path / "eyes")
    eye_id = store.eyes()[0]["id"]
    client.post(f"/eyes/{eye_id}/visits", data={
        "photo": (io.BytesIO(photo()), "a.jpg"), "date": "2021-01-10"})
    assert started.wait(5)
    client.post(f"/eyes/{eye_id}/delete")
    go.set()
    time.sleep(0.1)
    client.post("/eyes", data={"name": "b", "side": "Left"})
    assert [e["name"] for e in store.eyes()] == ["b"]


def test_saving_waits_for_another_program_to_let_go(tmp_path):
    store = Store(tmp_path)
    eye = store.create("a", "Left")
    handle = open(store.path(eye["id"]) / "eye.json", encoding="utf-8")
    threading.Timer(0.3, handle.close).start()
    store.save({**eye, "name": "b"})
    assert store.get(eye["id"])["name"] == "b"


def test_photo_checks():
    assert check_photo(photo())[1] == ".jpg" and check_photo(photo(kind="PNG"))[1] == ".png"
    with pytest.raises(BadInput, match="too small"):
        check_photo(photo((300, 900)))
    with pytest.raises(BadInput, match="JPEG"):
        check_photo(photo(kind="GIF"))
    exif = Image.Exif()
    exif[0x0112] = 6
    data, extension = check_photo(photo((500, 800), exif=exif))
    assert extension == ".png" and Image.open(io.BytesIO(data)).size == (800, 500)


def test_reading_dates_and_vision():
    assert read_date("2024-02-29") == "2024-02-29"
    assert read_vision(" ") is None and read_vision("\u22124.5") == -4.5
    for bad in ("nan", "inf", "99"):
        with pytest.raises(BadInput):
            read_vision(bad)


def test_outlines_land_on_the_disc(tmp_path):
    """The outline must sit on a disc drawn at a known place in an off-centre photo."""
    image = np.zeros((900, 1200, 3), np.uint8)
    top, left, side = -50, 150, 1024                    # two photo pixels per mask pixel
    image[top + 412:top + 612, left + 412:left + 612] = 255
    Image.fromarray(image).save(tmp_path / "p.png")
    paths = close_up(tmp_path / "p.png", disc_mask(50), [top, left, side], tmp_path / "v.jpg")
    view = np.asarray(Image.open(tmp_path / "v.jpg").convert("L")) > 128
    rows, columns = np.where(view)
    points = np.array([p.split() for p in paths["disc"].strip("MZ").split("L")], float)
    assert points[:, 0].min() == pytest.approx(columns.min(), abs=2)
    assert points[:, 0].max() == pytest.approx(columns.max() + 1, abs=2)
    assert points[:, 1].min() == pytest.approx(rows.min(), abs=2)
    assert points[:, 1].max() == pytest.approx(rows.max() + 1, abs=2)


def test_markings_show_the_measured_heights_and_keep_flaws(tmp_path):
    """The bars give the ratio exactly, and smoothing must not hide a notch in the disc."""
    Image.new("RGB", (512, 512)).save(tmp_path / "p.png")
    rows, columns = np.mgrid[:512, :512] - 256
    from_centre = np.hypot(rows, columns)
    mask = (from_centre < 50).astype(np.uint8) + (from_centre < 25)
    mask[(columns > 38) & (abs(rows) < 6)] = 0
    paths = close_up(tmp_path / "p.png", mask, [0, 0, 512], tmp_path / "v.jpg")
    marks = markings(paths["disc"], paths["cup"], True)
    height = {name: bottom - top for name, _, top, bottom in marks["bars"]}
    assert height["cup"] / height["disc"] == pytest.approx(cdr_from_mask(mask)[0], abs=0.001)
    assert all(x < 480 for _, x, _, _ in marks["bars"])
    for name, drawn in marks["lines"]:
        before, after = path_points(paths[name]), path_points(drawn)
        gaps = np.hypot(*(before[:, None] - after[None]).transpose(2, 0, 1)).min(axis=1)
        assert gaps.max() < 10                      # about 2% of the close-up
        if name == "disc":
            middle = after[:, 1].mean()
            notch = after[(abs(after[:, 1] - middle) < 8) & (after[:, 0] > 240), 0].min()
            assert after[:, 0].max() - notch > 20   # the notch is about 30 deep


def test_markings_without_a_ratio_have_no_bars():
    square = "M10.0 10.0L90.0 10.0L90.0 90.0L10.0 90.0Z"
    assert markings("", "", False) == {"lines": [], "bars": []}
    assert markings(square, "", False)["bars"] == []
    assert len(markings(square, square, False)["lines"]) == 2


def test_chart_copes_with_awkward_data():
    assert chart([], title="t", decimals=2, least_span=0.2) == ""
    for points in ([(0, 0.5, "a")], [(0, 0.5, "a"), (0, 0.5, "b")], [(0, 0.5, '"<x>'), (9, 0.9, "b")]):
        svg = chart(points, title="t", decimals=2, least_span=0.2, band=[(0, 0.06), (0, 0.09)])
        assert "nan" not in svg and "<x>" not in svg
    assert ticks(0.4, 0.7) == [0.4, 0.5, 0.6, 0.7]


WORKER = """
import json, sys
from pathlib import Path
print("some library message"); print("#ready", flush=True)
for line in sys.stdin:
    path = Path(json.loads(line))
    if path.stem == "crash" and "cpu" not in sys.argv: sys.exit(1)
    if path.stem == "always": sys.exit(1)
    if path.stem == "hang": __import__("time").sleep(60)
    path.with_suffix(".json").write_text(str(__import__("os").getpid()))
    print("#done", flush=True)
"""


@pytest.fixture
def automorph(tmp_path):
    (tmp_path / "worker.py").write_text(WORKER)
    run = AutoMorph(tmp_path, sys.executable, patience=5)
    run.command = [sys.executable, str(tmp_path / "worker.py")]
    yield run
    run.stop()


def test_one_process_measures_every_photo(automorph, tmp_path):
    automorph([])
    automorph([tmp_path / "a.jpg", tmp_path / "b.jpg"])
    automorph([tmp_path / "c.jpg"])
    assert len({(tmp_path / f"{n}.json").read_text() for n in "abc"}) == 1


def test_a_crash_is_tried_again_on_the_processor(automorph, tmp_path):
    automorph([tmp_path / "a.jpg", tmp_path / "crash.jpg", tmp_path / "b.jpg"])
    assert all((tmp_path / f"{n}.json").exists() for n in ("a", "crash", "b"))


def test_a_photo_that_always_fails_does_not_block_later_ones(automorph, tmp_path):
    automorph([tmp_path / "always.jpg"])
    automorph([tmp_path / "a.jpg"])
    assert not (tmp_path / "always.json").exists() and (tmp_path / "a.json").exists()


def test_a_hung_process_is_stopped(automorph, tmp_path):
    automorph.patience = 1.5
    automorph([tmp_path / "hang.jpg"])
    assert automorph.process is None


def test_setup_problems(tmp_path):
    assert "has not been set" in find_problem(tmp_path, None)
    assert "no Python" in find_problem(tmp_path, tmp_path / "python.exe")
