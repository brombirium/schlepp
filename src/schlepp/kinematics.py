from __future__ import annotations
import math

from .models import Arc, Maneuver, Straight, Vehicle, VehicleState

_DEFAULT_STEP_M = 0.05
_DEFAULT_STEP_DEG = 0.5


def _rotate(x: float, y: float, cx: float, cy: float, angle_rad: float) -> tuple[float, float]:
    dx, dy = x - cx, y - cy
    cos_a, sin_a = math.cos(angle_rad), math.sin(angle_rad)
    return cx + dx * cos_a - dy * sin_a, cy + dx * sin_a + dy * cos_a


def _update_trailer(
    hitch_x: float,
    hitch_y: float,
    trailer_x: float,
    trailer_y: float,
    trailer_heading: float,
    wheelbase: float,
) -> tuple[float, float, float]:
    """Propagate trailer state given new hitch position."""
    new_heading = math.atan2(hitch_y - trailer_y, hitch_x - trailer_x)
    new_x = hitch_x - wheelbase * math.cos(new_heading)
    new_y = hitch_y - wheelbase * math.sin(new_heading)
    return new_x, new_y, new_heading


def _hitch(x: float, y: float, heading: float, offset: float) -> tuple[float, float]:
    return x - offset * math.cos(heading), y - offset * math.sin(heading)


def simulate(
    vehicle: Vehicle,
    maneuver: Maneuver,
    straight_step: float = _DEFAULT_STEP_M,
    arc_step: float = _DEFAULT_STEP_DEG,
) -> list[VehicleState]:
    x, y, heading = 0.0, 0.0, 0.0
    dist = 0.0

    hitch_offset = vehicle.effective_hitch_offset()
    has_trailer = vehicle.trailer is not None

    if has_trailer:
        t = vehicle.trailer
        hx, hy = _hitch(x, y, heading, hitch_offset)
        trailer_heading = heading
        trailer_x = hx - t.wheelbase * math.cos(trailer_heading)
        trailer_y = hy - t.wheelbase * math.sin(trailer_heading)
    else:
        trailer_x = trailer_y = trailer_heading = None

    states: list[VehicleState] = [
        VehicleState(x, y, heading, dist, trailer_x, trailer_y, trailer_heading)
    ]

    for segment in maneuver.segments:
        if isinstance(segment, Straight):
            n = max(1, round(segment.length / straight_step))
            step = segment.length / n
            for _ in range(n):
                x += step * math.cos(heading)
                y += step * math.sin(heading)
                dist += step
                if has_trailer:
                    hx, hy = _hitch(x, y, heading, hitch_offset)
                    trailer_x, trailer_y, trailer_heading = _update_trailer(
                        hx, hy, trailer_x, trailer_y, trailer_heading, vehicle.trailer.wheelbase
                    )
                states.append(VehicleState(x, y, heading, dist, trailer_x, trailer_y, trailer_heading))

        elif isinstance(segment, Arc):
            n = max(1, round(abs(segment.angle) / arc_step))
            step_rad = math.radians(segment.angle) / n
            arc_radius = segment.radius
            for _ in range(n):
                # Turning center is perpendicular to heading (left for positive angle)
                sin_h, cos_h = math.sin(heading), math.cos(heading)
                cx = x - arc_radius * sin_h * math.copysign(1, step_rad)
                cy = y + arc_radius * cos_h * math.copysign(1, step_rad)
                x, y = _rotate(x, y, cx, cy, step_rad)
                heading += step_rad
                arc_step_m = arc_radius * abs(step_rad)
                dist += arc_step_m
                if has_trailer:
                    hx, hy = _hitch(x, y, heading, hitch_offset)
                    trailer_x, trailer_y, trailer_heading = _update_trailer(
                        hx, hy, trailer_x, trailer_y, trailer_heading, vehicle.trailer.wheelbase
                    )
                states.append(VehicleState(x, y, heading, dist, trailer_x, trailer_y, trailer_heading))

    return states
