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
    # slash preserved as path separator, colon stripped
    assert resolve_frame_name(frame, []) == "foo/barbaz"


def test_resolve_frame_name_backslash_normalized():
    frame = make_frame(name="foo\\bar")
    assert resolve_frame_name(frame, []) == "foo/bar"


def test_resolve_frame_name_slash_path():
    frame = make_frame(name="api/v2/overview")
    assert resolve_frame_name(frame, []) == "api/v2/overview"


def test_resolve_frame_name_leading_trailing_slash():
    frame = make_frame(name="/foo/bar/")
    # empty components from leading/trailing slashes are dropped
    assert resolve_frame_name(frame, []) == "foo/bar"


def test_resolve_frame_name_from_text():
    frame = make_frame(id="f1", name=None)
    text = make_text(frame_id="f1", text="Button Press", x=10, y=5)
    result = resolve_frame_name(frame, [frame, text])
    assert result == "button_press"


def test_resolve_frame_name_from_text_strips_slash():
    # slashes in text content are stripped (subdirs only apply to explicit frame names)
    frame = make_frame(id="f1", name=None)
    text = make_text(frame_id="f1", text="input/output", x=0, y=0)
    result = resolve_frame_name(frame, [frame, text])
    assert result == "inputoutput"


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
    # PNG is 420x220: canvas 200x100 at scale=2, plus 10px padding on each side (2*10=20)
    canvas_bounds = {"min_x": 0, "max_x": 200, "min_y": 0, "max_y": 100, "width": 200, "height": 100}
    image_size = (420, 220)
    x, y, w, h = transform_coordinates(50, 25, 100, 50, canvas_bounds, image_size)
    # export_scale = (420-20)/200 = 2.0, (220-20)/100 = 2.0
    assert x == 110   # 50 * 2 + 10 (padding)
    assert y == 60    # 25 * 2 + 10 (padding)
    assert w == 200   # 100 * 2
    assert h == 100   # 50 * 2
