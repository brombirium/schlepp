import xml.etree.ElementTree as ET
import pytest
from schlepp.envelope import compute_envelope
from schlepp.kinematics import simulate
from schlepp.models import Maneuver, Straight, Vehicle, VehicleSegment
from schlepp.svg_export import render_svg, _ghost_states

_CAR = Vehicle(tractor=VehicleSegment(wheelbase=2.7, front_overhang=0.9, rear_overhang=0.5, width=1.8))


def _svg():
    states = simulate(_CAR, Maneuver([Straight(length=10.0)]))
    env = compute_envelope(states, _CAR)
    return render_svg(env, states, _CAR), states, env


class TestSVGStructure:
    def setup_method(self):
        self.svg_str, self.states, self.env = _svg()
        self.root = ET.fromstring(self.svg_str)

    def test_valid_xml(self):
        assert self.root.tag == "{http://www.w3.org/2000/svg}svg"

    def test_three_layer_groups(self):
        ns = {"svg": "http://www.w3.org/2000/svg"}
        groups = self.root.findall("svg:g", ns)
        ids = {g.attrib.get("id") for g in groups}
        assert {"envelope", "ghosts", "reference-path"} == ids

    def test_envelope_has_path_element(self):
        ns = {"svg": "http://www.w3.org/2000/svg"}
        groups = {g.attrib.get("id"): g for g in self.root.findall("svg:g", ns)}
        env_group = groups["envelope"]
        paths = env_group.findall("svg:path", ns)
        assert len(paths) == 1

    def test_reference_path_has_polyline(self):
        ns = {"svg": "http://www.w3.org/2000/svg"}
        groups = {g.attrib.get("id"): g for g in self.root.findall("svg:g", ns)}
        ref_group = groups["reference-path"]
        polylines = ref_group.findall("svg:polyline", ns)
        assert len(polylines) == 1

    def test_viewbox_present(self):
        assert "viewBox" in self.root.attrib

    def test_ghosts_non_empty(self):
        ns = {"svg": "http://www.w3.org/2000/svg"}
        groups = {g.attrib.get("id"): g for g in self.root.findall("svg:g", ns)}
        ghost_group = groups["ghosts"]
        assert len(list(ghost_group)) > 0


class TestGhostDensity:
    def _states_for_length(self, length: float):
        car = Vehicle(tractor=VehicleSegment(wheelbase=2.7, front_overhang=0.9, rear_overhang=0.5, width=1.8))
        return simulate(car, Maneuver([Straight(length=length)]))

    def test_interval_5m_on_20m_straight(self):
        states = self._states_for_length(20.0)
        ghosts = _ghost_states(states, interval=5.0)
        # Expect ghosts at 0, 5, 10, 15, 20 → 5 positions
        assert len(ghosts) == 5
        assert ghosts[0].dist == pytest.approx(0.0, abs=0.1)
        assert ghosts[-1].dist == pytest.approx(20.0, abs=0.1)

    def test_smaller_interval_gives_more_ghosts(self):
        states = self._states_for_length(20.0)
        dense = _ghost_states(states, interval=1.0)
        sparse = _ghost_states(states, interval=5.0)
        assert len(dense) > len(sparse)

    def test_first_and_last_always_included(self):
        states = self._states_for_length(7.3)  # odd length to stress edge case
        for interval in (2.0, 3.0, 10.0):
            ghosts = _ghost_states(states, interval=interval)
            assert ghosts[0] is states[0]
            assert ghosts[-1] is states[-1]

    def test_svg_ghost_count_matches_interval(self):
        car = Vehicle(tractor=VehicleSegment(wheelbase=2.7, front_overhang=0.9, rear_overhang=0.5, width=1.8))
        states = simulate(car, Maneuver([Straight(length=20.0)]))
        env = compute_envelope(states, car)
        svg_str = render_svg(env, states, car, ghost_interval=5.0)
        root = ET.fromstring(svg_str)
        ns = {"svg": "http://www.w3.org/2000/svg"}
        groups = {g.attrib.get("id"): g for g in root.findall("svg:g", ns)}
        n_ghosts = len(list(groups["ghosts"]))
        assert n_ghosts == 5
