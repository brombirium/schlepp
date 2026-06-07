import math
import pytest
from schlepp.kinematics import simulate
from schlepp.models import Arc, Maneuver, Straight, Vehicle, VehicleSegment

TOL = 1e-3

_CAR = Vehicle(tractor=VehicleSegment(wheelbase=2.7, front_overhang=0.9, rear_overhang=0.5, width=1.8))


def _maneuver(*segs) -> Maneuver:
    return Maneuver(segments=list(segs))


class TestStraight:
    def test_states_on_x_axis(self):
        states = simulate(_CAR, _maneuver(Straight(length=10.0)))
        for s in states:
            assert abs(s.y) < TOL
            assert s.heading == pytest.approx(0.0, abs=TOL)

    def test_final_x_equals_length(self):
        states = simulate(_CAR, _maneuver(Straight(length=10.0)))
        assert states[-1].x == pytest.approx(10.0, abs=TOL)

    def test_accumulated_dist(self):
        states = simulate(_CAR, _maneuver(Straight(length=5.0)))
        assert states[-1].dist == pytest.approx(5.0, abs=TOL)

    def test_start_at_origin(self):
        states = simulate(_CAR, _maneuver(Straight(length=1.0)))
        assert states[0].x == pytest.approx(0.0)
        assert states[0].y == pytest.approx(0.0)
        assert states[0].heading == pytest.approx(0.0)


class TestArcLeft90:
    """90° left arc of radius 10m: Reference Point should end at (R, R) relative to start."""

    def setup_method(self):
        self.states = simulate(_CAR, _maneuver(Arc(radius=10.0, angle=90.0)))

    def test_final_position(self):
        s = self.states[-1]
        assert s.x == pytest.approx(10.0, abs=TOL)
        assert s.y == pytest.approx(10.0, abs=TOL)

    def test_final_heading(self):
        s = self.states[-1]
        assert s.heading == pytest.approx(math.pi / 2, abs=TOL)

    def test_arc_length(self):
        s = self.states[-1]
        assert s.dist == pytest.approx(math.pi / 2 * 10.0, abs=TOL)


class TestArc180:
    """180° left arc of radius 10m: Reference Point should end at (0, 2R)."""

    def test_final_position(self):
        states = simulate(_CAR, _maneuver(Arc(radius=10.0, angle=180.0)))
        s = states[-1]
        assert s.x == pytest.approx(0.0, abs=TOL)
        assert s.y == pytest.approx(20.0, abs=TOL)
        assert s.heading == pytest.approx(math.pi, abs=TOL)


class TestArcRight90:
    """90° right arc: ends at (R, -R) relative to start, heading -90°."""

    def test_final_position(self):
        states = simulate(_CAR, _maneuver(Arc(radius=10.0, angle=-90.0)))
        s = states[-1]
        assert s.x == pytest.approx(10.0, abs=TOL)
        assert s.y == pytest.approx(-10.0, abs=TOL)
        assert s.heading == pytest.approx(-math.pi / 2, abs=TOL)


class TestNoTrailer:
    def test_no_trailer_fields(self):
        states = simulate(_CAR, _maneuver(Straight(length=5.0)))
        for s in states:
            assert s.trailer_x is None
            assert s.trailer_y is None
            assert s.trailer_heading is None


class TestMultiSegment:
    """straight(5) → arc(90°, R=10) → straight(5): heading continuity and final position."""

    def setup_method(self):
        self.states = simulate(_CAR, _maneuver(
            Straight(length=5.0),
            Arc(radius=10.0, angle=90.0),
            Straight(length=5.0),
        ))

    def test_heading_continuous(self):
        headings = [s.heading for s in self.states]
        for a, b in zip(headings, headings[1:]):
            diff = abs(b - a)
            assert diff < math.radians(1.0), f"Heading jump {math.degrees(diff):.2f}° between consecutive states"

    def test_final_heading(self):
        assert self.states[-1].heading == pytest.approx(math.pi / 2, abs=TOL)

    def test_final_position(self):
        # straight(5) along X → arc 90° left R=10 → straight(5) along Y
        # After straight: (5, 0), heading 0
        # After arc: (5+10, 10) = (15, 10), heading π/2
        # After straight(5) in Y direction: (15, 15)
        s = self.states[-1]
        assert s.x == pytest.approx(15.0, abs=TOL)
        assert s.y == pytest.approx(15.0, abs=TOL)

    def test_accumulated_dist(self):
        total = 5.0 + math.pi / 2 * 10.0 + 5.0
        assert self.states[-1].dist == pytest.approx(total, abs=TOL)


_TRACTOR = VehicleSegment(wheelbase=4.0, front_overhang=1.0, rear_overhang=1.0, width=2.4)
_TRAILER_SEG = VehicleSegment(wheelbase=7.0, front_overhang=0.5, rear_overhang=1.0, width=2.4)
_TRUCK = Vehicle(tractor=_TRACTOR, trailer=_TRAILER_SEG, hitch_offset=1.0)


class TestTrailerKinematics:
    def test_trailer_fields_present(self):
        states = simulate(_TRUCK, _maneuver(Straight(length=5.0)))
        for s in states:
            assert s.trailer_x is not None
            assert s.trailer_heading is not None

    def test_trailer_aligned_on_straight(self):
        states = simulate(_TRUCK, _maneuver(Straight(length=20.0)))
        for s in states[5:]:  # skip initial transient
            assert s.trailer_heading == pytest.approx(s.heading, abs=1e-2)

    def test_trailer_lags_on_arc(self):
        states = simulate(_TRUCK, _maneuver(Arc(radius=15.0, angle=90.0)))
        final = states[-1]
        # Trailer heading must lag tractor heading
        assert final.trailer_heading < final.heading
        assert final.trailer_heading > 0  # but it has turned some

    def test_articulated_envelope_larger_than_rigid(self):
        from schlepp.envelope import compute_envelope
        maneuver = _maneuver(Arc(radius=15.0, angle=90.0))
        rigid = Vehicle(tractor=_TRACTOR)
        states_r = simulate(rigid, maneuver)
        states_t = simulate(_TRUCK, maneuver)
        env_rigid = compute_envelope(states_r, rigid)
        env_truck = compute_envelope(states_t, _TRUCK)
        assert env_truck.area > env_rigid.area
