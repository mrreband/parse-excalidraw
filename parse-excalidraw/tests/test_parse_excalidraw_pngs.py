import pytest
from parse_excalidraw_pngs import find_frames, resolve_frame_name, transform_coordinates


def make_frame(id="f1", name=None, x=0, y=0, width=100, height=100, is_deleted=False):
    return {"type": "frame", "id": id, "name": name, "x": x, "y": y, "width": width, "height": height, "isDeleted": is_deleted}


def make_text(id="t1", frame_id=None, text="Hello World", x=0, y=0):
    return {"type": "text", "id": id, "frameId": frame_id, "text": text, "x": x, "y": y}


# --- find_frames ---

def test_find_frames_basic():
    elements = [
        make_frame(id="f1"),
        {"type": "rectangle", "id": "r1"},
        make_frame(id="f2"),
    ]
    result = find_frames(elements)
    assert [el["id"] for el in result] == ["f1", "f2"]


def test_find_frames_skips_deleted():
    elements = [
        make_frame(id="f1"),
        make_frame(id="f2", is_deleted=True),
    ]
    result = find_frames(elements)
    assert [el["id"] for el in result] == ["f1"]


def test_find_frames_empty():
    assert find_frames([]) == []
    assert find_frames([{"type": "rectangle", "id": "r1"}]) == []


# --- resolve_frame_name ---

def test_resolve_frame_name_named():
    frame = make_frame(name="my frame")
    assert resolve_frame_name(frame, []) == "my frame"


def test_resolve_frame_name_sanitizes():
    frame = make_frame(name="foo/bar:baz")
    # slashes and colons are stripped
    assert resolve_frame_name(frame, []) == "foobarbaz"


def test_resolve_frame_name_from_text():
    frame = make_frame(id="f1", name=None)
    text = make_text(frame_id="f1", text="Button Press", x=10, y=5)
    result = resolve_frame_name(frame, [frame, text])
    assert result == "button_press"


def test_resolve_frame_name_picks_top_left():
    frame = make_frame(id="f1", name=None)
    t1 = make_text(id="t1", frame_id="f1", text="lower", x=0, y=50)
    t2 = make_text(id="t2", frame_id="f1", text="upper", x=0, y=10)
    result = resolve_frame_name(frame, [frame, t1, t2])
    assert result == "upper"


def test_resolve_frame_name_fallback():
    frame = make_frame(id="abc123", name=None)
    result = resolve_frame_name(frame, [frame])
    assert result == "abc123"


# --- transform_coordinates ---

def test_transform_coordinates_basic():
    canvas_bounds = {"min_x": 0, "max_x": 200, "min_y": 0, "max_y": 100, "width": 200, "height": 100}
    image_size = (400, 200)  # 2x scale
    x, y, w, h = transform_coordinates(50, 25, 100, 50, canvas_bounds, image_size)
    assert x == 100   # 50 * 2
    assert y == 50    # 25 * 2
    assert w == 250   # 100 * 2 + 50
    assert h == 150   # 50 * 2 + 50
