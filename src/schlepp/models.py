from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class VehicleSegment:
    wheelbase: float
    front_overhang: float
    rear_overhang: float
    width: float


@dataclass
class Vehicle:
    tractor: VehicleSegment
    trailer: VehicleSegment | None = None
    hitch_offset: float | None = None  # distance from tractor rear axle to hitch; defaults to tractor.rear_overhang

    def effective_hitch_offset(self) -> float:
        if self.hitch_offset is not None:
            return self.hitch_offset
        return self.tractor.rear_overhang


@dataclass
class Straight:
    length: float


@dataclass
class Arc:
    radius: float
    angle: float  # degrees; positive = left (CCW), negative = right (CW)


PathSegment = Straight | Arc


@dataclass
class Maneuver:
    segments: list[PathSegment] = field(default_factory=list)


@dataclass
class RenderConfig:
    ghost_interval: float = 2.0   # metres between ghost outlines
    px_per_m: float = 100.0
    straight_step: float = 0.05   # simulation step size along straight segments (metres)
    arc_step: float = 0.5         # simulation step size along arc segments (degrees)
    show_ghosts: bool = True            # draw ghost vehicle outlines along the path
    show_axles: bool = False            # draw axle lines on ghost outlines
    show_reference_point: bool = False  # draw a dot at the reference point on each ghost
    show_axle_traces: bool = False      # draw path traces for all non-reference axle centres
    show_scale: bool = False            # draw a 0–5 m scale bar


@dataclass
class VehicleState:
    x: float          # tractor rear axle X (Reference Point)
    y: float          # tractor rear axle Y (Reference Point)
    heading: float    # tractor heading in radians; 0 = +X direction
    dist: float = 0.0  # accumulated path length at this state
    trailer_x: float | None = None
    trailer_y: float | None = None
    trailer_heading: float | None = None
