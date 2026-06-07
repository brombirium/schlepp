import pytest
import tempfile
from pathlib import Path
from schlepp.loader import load
from schlepp.models import Arc, Straight


def _write(content: str) -> Path:
    f = tempfile.NamedTemporaryFile(suffix=".toml", delete=False, mode="w")
    f.write(content)
    f.close()
    return Path(f.name)


VALID_STRAIGHT = """
[vehicle]
wheelbase = 2.7
front_overhang = 0.9
rear_overhang = 0.5
width = 1.8

[[path]]
type = "straight"
length = 10.0
"""

VALID_WITH_TRAILER = """
[vehicle]
wheelbase = 4.5
front_overhang = 1.2
rear_overhang = 1.0
width = 2.5
hitch_offset = 1.5

[vehicle.trailer]
wheelbase = 7.0
front_overhang = 0.5
rear_overhang = 1.0
width = 2.5

[[path]]
type = "straight"
length = 5.0
"""


class TestValidLoad:
    def test_straight_parses(self):
        v, m, _ = load(_write(VALID_STRAIGHT))
        assert v.tractor.wheelbase == pytest.approx(2.7)
        assert len(m.segments) == 1
        assert isinstance(m.segments[0], Straight)
        assert m.segments[0].length == pytest.approx(10.0)

    def test_no_trailer_by_default(self):
        v, _, _ = load(_write(VALID_STRAIGHT))
        assert v.trailer is None

    def test_trailer_parsed(self):
        v, _, _ = load(_write(VALID_WITH_TRAILER))
        assert v.trailer is not None
        assert v.trailer.wheelbase == pytest.approx(7.0)
        assert v.hitch_offset == pytest.approx(1.5)

    def test_default_render_config(self):
        _, _, r = load(_write(VALID_STRAIGHT))
        assert r.ghost_interval == pytest.approx(2.0)
        assert r.px_per_m == pytest.approx(100.0)

    def test_custom_render_config(self):
        toml = VALID_STRAIGHT + '\n[render]\nghost_interval = 5.0\npx_per_m = 50.0\n'
        _, _, r = load(_write(toml))
        assert r.ghost_interval == pytest.approx(5.0)
        assert r.px_per_m == pytest.approx(50.0)

    def test_render_zero_interval_rejected(self):
        toml = VALID_STRAIGHT + '\n[render]\nghost_interval = 0.0\n'
        with pytest.raises(ValueError, match="ghost_interval"):
            load(_write(toml))


class TestValidationErrors:
    def test_missing_vehicle(self):
        with pytest.raises(ValueError, match="vehicle"):
            load(_write('[[path]]\ntype = "straight"\nlength = 1.0\n'))

    def test_missing_path(self):
        with pytest.raises(ValueError, match="path"):
            load(_write("[vehicle]\nwheelbase=2.7\nfront_overhang=0.9\nrear_overhang=0.5\nwidth=1.8\n"))

    def test_missing_wheelbase(self):
        toml = VALID_STRAIGHT.replace("wheelbase = 2.7\n", "")
        with pytest.raises(ValueError, match="wheelbase"):
            load(_write(toml))

    def test_zero_radius_arc(self):
        toml = '[vehicle]\nwheelbase=2.7\nfront_overhang=0.9\nrear_overhang=0.5\nwidth=1.8\n[[path]]\ntype="arc"\nradius=0\nangle=90\n'
        with pytest.raises(ValueError, match="radius"):
            load(_write(toml))

    def test_empty_path(self):
        with pytest.raises(ValueError):
            load(_write("[vehicle]\nwheelbase=2.7\nfront_overhang=0.9\nrear_overhang=0.5\nwidth=1.8\n"))

    def test_unknown_segment_type(self):
        toml = '[vehicle]\nwheelbase=2.7\nfront_overhang=0.9\nrear_overhang=0.5\nwidth=1.8\n[[path]]\ntype="curve"\nlength=5\n'
        with pytest.raises(ValueError, match="unknown type"):
            load(_write(toml))
