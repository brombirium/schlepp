from __future__ import annotations
import argparse
import sys
from pathlib import Path

from .envelope import compute_envelope
from .kinematics import simulate
from .loader import load
from .svg_export import render_svg


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="schlepp",
        description="Compute and render Schleppkurven (swept-path diagrams).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="Simulate a maneuver and write SVG output.")
    run_p.add_argument("file", type=Path, help="Path to the maneuver TOML file.")
    run_p.add_argument("--output", "-o", type=Path, default=None, help="Output SVG path.")

    args = parser.parse_args()

    if args.command == "run":
        try:
            vehicle, maneuver, render = load(args.file)
        except (ValueError, FileNotFoundError) as e:
            print(f"Error loading {args.file}: {e}", file=sys.stderr)
            sys.exit(1)

        states = simulate(vehicle, maneuver, straight_step=render.straight_step, arc_step=render.arc_step)
        envelope = compute_envelope(states, vehicle)
        svg = render_svg(
            envelope, states, vehicle,
            ghost_interval=render.ghost_interval,
            px_per_m=render.px_per_m,
            show_ghosts=render.show_ghosts,
            show_axles=render.show_axles,
            show_reference_point=render.show_reference_point,
            show_axle_traces=render.show_axle_traces,
            show_scale=render.show_scale,
        )

        out = args.output or args.file.with_suffix(".svg")
        out.write_text(svg, encoding="utf-8")
        print(f"Written: {out}")
