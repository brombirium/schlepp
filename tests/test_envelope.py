import pytest
from shapely import Point
from schlepp.envelope import compute_envelope
from schlepp.kinematics import simulate
from schlepp.models import Arc, Maneuver, Straight, Vehicle, VehicleSegment

TOL = 0.05

_SEG = VehicleSegment(wheelbase=4.0, front_overhang=1.0, rear_overhang=1.0, width=2.0)
_CAR = Vehicle(tractor=_SEG)

# Body extends from -1 (rear) to +5 (front) longitudinally, ±1 laterally


class TestStraightEnvelope:
    def setup_method(self):
        length = 10.0
        states = simulate(_CAR, Maneuver([Straight(length=length)]))
        self.env = compute_envelope(states, _CAR)
        self.length = length

    def test_bounding_box_x(self):
        b = self.env.bounds  # (minx, miny, maxx, maxy)
        assert b[0] == pytest.approx(-1.0, abs=TOL)  # rear overhang at start
        assert b[2] == pytest.approx(self.length + 5.0, abs=TOL)  # front at end: length + wheelbase + front_overhang

    def test_bounding_box_y(self):
        b = self.env.bounds
        assert b[1] == pytest.approx(-1.0, abs=TOL)  # half width
        assert b[3] == pytest.approx(1.0, abs=TOL)

    def test_interior_point_contained(self):
        assert self.env.contains(Point(5.0, 0.0))

    def test_exterior_point_not_contained(self):
        assert not self.env.contains(Point(5.0, 2.0))


class TestArcEnvelope:
    def setup_method(self):
        states = simulate(_CAR, Maneuver([Arc(radius=10.0, angle=90.0)]))
        self.env = compute_envelope(states, _CAR)

    def test_outer_corner_contained(self):
        # Outer front corner traces the outermost arc; radius = 10 + wheelbase + front_overhang = 15
        # A point at roughly (10, 10) (arc end position) should be inside
        assert self.env.contains(Point(10.0, 10.0))

    def test_inner_region_not_in_envelope(self):
        # Deep inside the turn (at the turning center offset region) should be outside
        # Turning center for left 90° arc from (0,0) heading 0, radius 10: center at (0, 10)
        # Inner radius ≈ 10 - rear_overhang - width/2 = 10 - 1 - 1 = 8
        # A point at (0.5, 10.0) should be outside the envelope
        assert not self.env.contains(Point(0.5, 10.0))
