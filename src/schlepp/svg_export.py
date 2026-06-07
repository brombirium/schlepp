from __future__ import annotations
import math

from shapely import Polygon

from .envelope import body_polygon
from .models import Vehicle, VehicleState

_GHOST_INTERVAL_M = 2.0
_MARGIN = 1.0      # SVG margin in metres
_PX_PER_M = 100.0  # pixel scale for browser/viewer display

# Colours for axle traces (tractor-front, trailer-rear, trailer-front/hitch)
_TRACE_COLORS = ["#0070d0", "#00a040", "#9000c0"]


def _ghost_states(states: list[VehicleState], interval: float) -> list[VehicleState]:
    if not states:
        return []
    result = [states[0]]
    next_threshold = interval
    for s in states[1:]:
        if s.dist >= next_threshold:
            result.append(s)
            next_threshold = s.dist + interval
    if result[-1] is not states[-1]:
        result.append(states[-1])
    return result


def _axle_endpoints(
    cx: float, cy: float, heading: float, width: float
) -> tuple[float, float, float, float]:
    """World-coord endpoints of an axle line perpendicular to heading."""
    half_w = width / 2
    px = -math.sin(heading) * half_w  # left-perpendicular direction
    py = math.cos(heading) * half_w
    return cx - px, cy - py, cx + px, cy + py


def _front_axle(s: VehicleState, wheelbase: float) -> tuple[float, float]:
    return (
        s.x + wheelbase * math.cos(s.heading),
        s.y + wheelbase * math.sin(s.heading),
    )


def _trailer_front(s: VehicleState, wheelbase: float) -> tuple[float, float]:
    return (
        s.trailer_x + wheelbase * math.cos(s.trailer_heading),
        s.trailer_y + wheelbase * math.sin(s.trailer_heading),
    )


_SCALE_BAR_M = 5         # total length of scale bar in metres
_SCALE_BAR_LEFT = 0.3    # offset from left SVG edge (viewBox units)
# Bar sits 0.75 m from SVG bottom; ticks + labels fit within the 1 m bottom margin.
# Layout (distances from SVG bottom edge):
#   labels baseline  ≈ 0.30 m
#   tick bottom      ≈ 0.62 m
#   bar line         = 0.75 m
#   tick top         ≈ 0.88 m   ← all within the 1 m margin
_SCALE_BAR_BOTTOM = 0.75
_SCALE_FONT = 0.35       # metres; 35 px at default 100 px/m
_SCALE_BAR_MIN_WIDTH = _SCALE_BAR_LEFT + _SCALE_BAR_M + 0.7  # room for bar + "m" label


def _scale_bar_svg(width: float, height: float) -> list[str]:
    """SVG elements for a 0–5 m scale bar, placed in SVG coordinate space."""
    bar_x = _SCALE_BAR_LEFT
    bar_y = height - _SCALE_BAR_BOTTOM
    color = "#333333"
    stroke_w = "0.04"
    font_size = _SCALE_FONT
    tick_major = 0.13
    tick_minor = 0.08
    label_gap = 0.07
    # SVG text y is the baseline; cap-height ≈ 0.7 × font_size above it.
    # We want the top of the glyphs to clear the tick bottom by label_gap.
    # → baseline = bar_y + tick_major + label_gap + 0.7 * font_size
    label_y = bar_y + tick_major + label_gap + 0.7 * font_size

    out = [f'  <g id="scale" font-family="sans-serif" font-size="{font_size}" fill="{color}" text-anchor="middle">']

    # Baseline
    out.append(
        f'    <line x1="{bar_x:.4f}" y1="{bar_y:.4f}" '
        f'x2="{bar_x + _SCALE_BAR_M:.4f}" y2="{bar_y:.4f}" '
        f'stroke="{color}" stroke-width="{stroke_w}"/>'
    )

    for i in range(_SCALE_BAR_M + 1):
        x = bar_x + i
        th = tick_major if i in (0, _SCALE_BAR_M) else tick_minor
        out.append(
            f'    <line x1="{x:.4f}" y1="{bar_y - th:.4f}" '
            f'x2="{x:.4f}" y2="{bar_y + th:.4f}" '
            f'stroke="{color}" stroke-width="{stroke_w}"/>'
        )
        out.append(f'    <text x="{x:.4f}" y="{label_y:.4f}">{i}</text>')

    # "m" unit label after the last tick
    unit_x = bar_x + _SCALE_BAR_M + 0.22
    out.append(f'    <text x="{unit_x:.4f}" y="{label_y:.4f}" text-anchor="start">m</text>')

    out.append("  </g>")
    return out


def render_svg(
    envelope: Polygon,
    states: list[VehicleState],
    vehicle: Vehicle,
    ghost_interval: float = _GHOST_INTERVAL_M,
    px_per_m: float = _PX_PER_M,
    show_ghosts: bool = True,
    show_axles: bool = False,
    show_reference_point: bool = False,
    show_axle_traces: bool = False,
    show_scale: bool = False,
) -> str:
    # Bounding box (world coords, Y-up)
    all_x = list(envelope.exterior.coords.xy[0])
    all_y = list(envelope.exterior.coords.xy[1])
    x_min = min(all_x) - _MARGIN
    x_max = max(all_x) + _MARGIN
    y_min = min(all_y) - _MARGIN
    y_max = max(all_y) + _MARGIN

    # Ensure the scale bar fits horizontally; expand x_max if needed
    if show_scale:
        required_width = x_min + _SCALE_BAR_MIN_WIDTH
        if x_max < required_width:
            x_max = required_width

    width = x_max - x_min
    height = y_max - y_min

    def tx(x: float) -> float:
        return x - x_min

    def ty(y: float) -> float:
        return y_max - y  # Y-flip

    def transform_poly(poly: Polygon) -> str:
        coords = list(poly.exterior.coords)
        parts = []
        for i, (x, y) in enumerate(coords[:-1]):
            cmd = "M" if i == 0 else "L"
            parts.append(f"{cmd}{tx(x):.4f},{ty(y):.4f}")
        parts.append("Z")
        return " ".join(parts)

    def transform_pts(pts: list[tuple[float, float]]) -> str:
        return " ".join(f"{tx(x):.4f},{ty(y):.4f}" for x, y in pts)

    def line_tag(x1, y1, x2, y2, stroke, width_val, extra=""):
        return (
            f'    <line x1="{tx(x1):.4f}" y1="{ty(y1):.4f}" '
            f'x2="{tx(x2):.4f}" y2="{ty(y2):.4f}" '
            f'stroke="{stroke}" stroke-width="{width_val}" {extra}/>'
        )

    ref_pts = [(s.x, s.y) for s in states]
    ghosts = _ghost_states(states, ghost_interval)

    px_w = width * px_per_m
    px_h = height * px_per_m

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width:.4f} {height:.4f}" '
        f'width="{px_w:.0f}" height="{px_h:.0f}">',
        "  <!-- schlepp: swept-path diagram -->",
        '  <g id="envelope">',
        f'    <path d="{transform_poly(envelope)}" '
        f'fill="#b0c8e8" fill-opacity="0.5" stroke="#2060a0" stroke-width="0.05"/>',
        "  </g>",
        '  <g id="reference-path">',
        f'    <polyline points="{transform_pts(ref_pts)}" '
        f'fill="none" stroke="#e04000" stroke-width="0.04" stroke-dasharray="0.2 0.1"/>',
        "  </g>",
    ]

    # Axle traces (drawn before ghosts so outlines appear on top)
    if show_axle_traces:
        lines.append('  <g id="axle-traces">')
        traces: list[tuple[str, list[tuple[float, float]]]] = []

        traces.append((_TRACE_COLORS[0], [_front_axle(s, vehicle.tractor.wheelbase) for s in states]))

        if vehicle.trailer is not None:
            traces.append((_TRACE_COLORS[1], [(s.trailer_x, s.trailer_y) for s in states if s.trailer_x is not None]))
            traces.append((_TRACE_COLORS[2], [_trailer_front(s, vehicle.trailer.wheelbase) for s in states if s.trailer_x is not None]))

        for color, pts in traces:
            if pts:
                lines.append(
                    f'    <polyline points="{transform_pts(pts)}" '
                    f'fill="none" stroke="{color}" stroke-width="0.04" stroke-dasharray="0.15 0.08"/>'
                )
        lines.append("  </g>")

    lines.append('  <g id="ghosts">')

    if show_ghosts:
        for s in ghosts:
            # Tractor body outline
            tp = body_polygon(s.x, s.y, s.heading, vehicle.tractor)
            lines.append(
                f'    <path d="{transform_poly(tp)}" '
                f'fill="none" stroke="#404040" stroke-width="0.03"/>'
            )

            if show_axles:
                # Tractor rear axle
                x1, y1, x2, y2 = _axle_endpoints(s.x, s.y, s.heading, vehicle.tractor.width)
                lines.append(line_tag(x1, y1, x2, y2, "#404040", "0.04"))
                # Tractor front axle + centre dot
                fax, fay = _front_axle(s, vehicle.tractor.wheelbase)
                x1, y1, x2, y2 = _axle_endpoints(fax, fay, s.heading, vehicle.tractor.width)
                lines.append(line_tag(x1, y1, x2, y2, _TRACE_COLORS[0], "0.04"))
                lines.append(f'    <circle cx="{tx(fax):.4f}" cy="{ty(fay):.4f}" r="0.12" fill="{_TRACE_COLORS[0]}" stroke="none"/>')

            if show_reference_point:
                lines.append(
                    f'    <circle cx="{tx(s.x):.4f}" cy="{ty(s.y):.4f}" r="0.12" '
                    f'fill="#e04000" stroke="none"/>'
                )

            if vehicle.trailer is not None and s.trailer_x is not None:
                trp = body_polygon(s.trailer_x, s.trailer_y, s.trailer_heading, vehicle.trailer)
                lines.append(
                    f'    <path d="{transform_poly(trp)}" '
                    f'fill="none" stroke="#606060" stroke-width="0.03" stroke-dasharray="0.15 0.05"/>'
                )

                if show_axles:
                    # Trailer rear axle + centre dot
                    x1, y1, x2, y2 = _axle_endpoints(s.trailer_x, s.trailer_y, s.trailer_heading, vehicle.trailer.width)
                    lines.append(line_tag(x1, y1, x2, y2, _TRACE_COLORS[1], "0.04"))
                    lines.append(f'    <circle cx="{tx(s.trailer_x):.4f}" cy="{ty(s.trailer_y):.4f}" r="0.12" fill="{_TRACE_COLORS[1]}" stroke="none"/>')
                    # Trailer front axle / hitch + centre dot
                    tfx, tfy = _trailer_front(s, vehicle.trailer.wheelbase)
                    x1, y1, x2, y2 = _axle_endpoints(tfx, tfy, s.trailer_heading, vehicle.trailer.width)
                    lines.append(line_tag(x1, y1, x2, y2, _TRACE_COLORS[2], "0.04"))
                    lines.append(f'    <circle cx="{tx(tfx):.4f}" cy="{ty(tfy):.4f}" r="0.12" fill="{_TRACE_COLORS[2]}" stroke="none"/>')

    lines.append("  </g>")

    if show_scale:
        lines.extend(_scale_bar_svg(width, height))

    lines.append("</svg>")
    return "\n".join(lines)
