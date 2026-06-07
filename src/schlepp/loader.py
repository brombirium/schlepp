from __future__ import annotations
import tomllib
from pathlib import Path

from .models import Arc, Maneuver, RenderConfig, Straight, Vehicle, VehicleSegment


def _parse_segment(seg: dict) -> VehicleSegment:
    required = ("wheelbase", "front_overhang", "rear_overhang", "width")
    for key in required:
        if key not in seg:
            raise ValueError(f"Vehicle segment missing required field '{key}'")
        if seg[key] < 0:
            raise ValueError(f"Vehicle segment field '{key}' must be non-negative")
    if seg["wheelbase"] <= 0:
        raise ValueError("Vehicle segment 'wheelbase' must be positive")
    if seg["width"] <= 0:
        raise ValueError("Vehicle segment 'width' must be positive")
    return VehicleSegment(
        wheelbase=float(seg["wheelbase"]),
        front_overhang=float(seg["front_overhang"]),
        rear_overhang=float(seg["rear_overhang"]),
        width=float(seg["width"]),
    )


def _parse_vehicle(v: dict) -> Vehicle:
    tractor = _parse_segment(v)
    trailer = _parse_segment(v["trailer"]) if "trailer" in v else None
    hitch_offset = float(v["hitch_offset"]) if "hitch_offset" in v else None
    if hitch_offset is not None and hitch_offset < 0:
        raise ValueError("'hitch_offset' must be non-negative")
    return Vehicle(tractor=tractor, trailer=trailer, hitch_offset=hitch_offset)


def _parse_path(segments: list[dict]) -> Maneuver:
    if not segments:
        raise ValueError("'path' must contain at least one segment")
    result = []
    for i, seg in enumerate(segments):
        t = seg.get("type")
        if t == "straight":
            if "length" not in seg:
                raise ValueError(f"Segment {i}: 'straight' requires 'length'")
            length = float(seg["length"])
            if length <= 0:
                raise ValueError(f"Segment {i}: 'length' must be positive")
            result.append(Straight(length=length))
        elif t == "arc":
            for key in ("radius", "angle"):
                if key not in seg:
                    raise ValueError(f"Segment {i}: 'arc' requires '{key}'")
            radius = float(seg["radius"])
            angle = float(seg["angle"])
            if radius <= 0:
                raise ValueError(f"Segment {i}: 'radius' must be positive")
            if angle == 0:
                raise ValueError(f"Segment {i}: 'angle' must be non-zero")
            result.append(Arc(radius=radius, angle=angle))
        else:
            raise ValueError(f"Segment {i}: unknown type '{t}'; expected 'straight' or 'arc'")
    return Maneuver(segments=result)


def _parse_render(r: dict) -> RenderConfig:
    cfg = RenderConfig()
    for key in ("ghost_interval", "px_per_m", "straight_step", "arc_step"):
        if key in r:
            v = float(r[key])
            if v <= 0:
                raise ValueError(f"'render.{key}' must be positive")
            setattr(cfg, key, v)
    for key in ("show_ghosts", "show_axles", "show_reference_point", "show_axle_traces", "show_scale"):
        if key in r:
            v = r[key]
            if not isinstance(v, bool):
                raise ValueError(f"'render.{key}' must be true or false")
            setattr(cfg, key, v)
    return cfg


def load(path: str | Path) -> tuple[Vehicle, Maneuver, RenderConfig]:
    with open(path, "rb") as f:
        data = tomllib.load(f)
    if "vehicle" not in data:
        raise ValueError("Maneuver file missing '[vehicle]' section")
    if "path" not in data:
        raise ValueError("Maneuver file missing '[[path]]' section")
    vehicle = _parse_vehicle(data["vehicle"])
    maneuver = _parse_path(data["path"])
    render = _parse_render(data.get("render", {}))
    return vehicle, maneuver, render
