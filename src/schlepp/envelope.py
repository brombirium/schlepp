from __future__ import annotations
import math

from shapely import Polygon, unary_union

from .models import Vehicle, VehicleSegment, VehicleState


def _body_polygon(rx: float, ry: float, heading: float, seg: VehicleSegment) -> Polygon:
    """Rectangle for a vehicle segment; rx/ry is the rear axle center."""
    l_front = seg.wheelbase + seg.front_overhang
    l_rear = seg.rear_overhang
    half_w = seg.width / 2
    cos_h, sin_h = math.cos(heading), math.sin(heading)

    local = [
        (-l_rear, -half_w),
        (-l_rear, +half_w),
        (+l_front, +half_w),
        (+l_front, -half_w),
    ]
    world = [
        (rx + lx * cos_h - ly * sin_h, ry + lx * sin_h + ly * cos_h)
        for lx, ly in local
    ]
    return Polygon(world)


def compute_envelope(states: list[VehicleState], vehicle: Vehicle) -> Polygon:
    polys = []
    for s in states:
        polys.append(_body_polygon(s.x, s.y, s.heading, vehicle.tractor))
        if vehicle.trailer is not None and s.trailer_x is not None:
            polys.append(_body_polygon(s.trailer_x, s.trailer_y, s.trailer_heading, vehicle.trailer))
    return unary_union(polys)


def body_polygon(rx: float, ry: float, heading: float, seg: VehicleSegment) -> Polygon:
    return _body_polygon(rx, ry, heading, seg)
