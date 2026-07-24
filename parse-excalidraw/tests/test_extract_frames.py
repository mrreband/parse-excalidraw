import pytest
from extract_frames import extract_frame


def make_frame(id="f1", x=0, y=0, width=100, height=100):
    return {"type": "frame", "id": id, "name": id, "x": x, "y": y, "width": width, "height": height}


def make_element(id="e1", frame_id="f1", x=0, y=0, **kwargs):
    return {"type": "rectangle", "id": id, "frameId": frame_id, "x": x, "y": y, **kwargs}


# --- coordinate shift ---

def test_shift_to_origin():
    frame = make_frame(x=50, y=30)
    el = make_element(x=50, y=30)
    shifted, _ = extract_frame(frame, [el], {})
    assert shifted[0]["x"] == 0
    assert shifted[0]["y"] == 0


def test_shift_preserves_offset():
    frame = make_frame(x=100, y=100)
    el = make_element(x=150, y=120)
    shifted, _ = extract_frame(frame, [el], {})
    assert shifted[0]["x"] == 50
    assert shifted[0]["y"] == 20


def test_points_arrays_unchanged():
    frame = make_frame(x=50, y=50)
    el = make_element(x=60, y=60, points=[[0, 0], [10, 20]])
    shifted, _ = extract_frame(frame, [el], {})
    assert shifted[0]["points"] == [[0, 0], [10, 20]]


# --- element filtering ---

def test_excludes_frame_element():
    frame = make_frame(id="f1")
    frame_el = {**frame, "frameId": "f1"}
    el = make_element(frame_id="f1")
    shifted, _ = extract_frame(frame, [frame_el, el], {})
    assert all(e["type"] != "frame" for e in shifted)


def test_excludes_other_frames():
    frame = make_frame(id="f1")
    el_in = make_element(id="e1", frame_id="f1")
    el_out = make_element(id="e2", frame_id="f2")
    shifted, _ = extract_frame(frame, [el_in, el_out], {})
    assert len(shifted) == 1
    assert shifted[0]["id"] == "e1"


def test_excludes_deleted():
    frame = make_frame(id="f1")
    el = make_element(frame_id="f1", isDeleted=True)
    shifted, _ = extract_frame(frame, [el], {})
    assert shifted == []


# --- files filtering ---

def test_files_filtered_to_referenced():
    frame = make_frame(id="f1")
    el = make_element(frame_id="f1", fileId="abc")
    files = {"abc": {"mimeType": "image/png"}, "xyz": {"mimeType": "image/png"}}
    _, filtered = extract_frame(frame, [el], files)
    assert "abc" in filtered
    assert "xyz" not in filtered


def test_files_empty_when_no_images():
    frame = make_frame(id="f1")
    el = make_element(frame_id="f1")
    files = {"abc": {"mimeType": "image/png"}}
    _, filtered = extract_frame(frame, [el], files)
    assert filtered == {}
