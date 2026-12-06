"""Entry point for a checkout, installed command, or portable zipapp."""

import argparse
from pathlib import Path

from .engraving import LIMITS, PALETTES, PATTERNS, Plate, render_svg
from .studio import serve


def main() -> None:
    parser = argparse.ArgumentParser(prog="rosette-press", description="Draw a geometric rosette and export it as SVG.")
    commands = parser.add_subparsers(dest="command")
    studio = commands.add_parser("studio", help="Open the local engraving studio (default).")
    studio.add_argument("--port", type=int, default=0, help="Local port; the default selects a free port.")
    studio.add_argument("--no-browser", action="store_true", help="Print the address without opening a browser.")
    render = commands.add_parser("render", help="Write a vector print without opening the studio.")
    render.add_argument("output", type=Path, help="A new SVG file to create.")
    render.add_argument("--pattern", choices=PATTERNS, default="aster")
    render.add_argument("--palette", choices=PALETTES, default="mulberry")
    for field, (low, high) in LIMITS.items():
        render.add_argument("--" + field, type=int, metavar="N", help=f"{field.title()} ({low} to {high}).")
    render.add_argument("--transparent", action="store_true", help="Omit the paper rectangle.")
    args = parser.parse_args()
    try:
        if args.command in (None, "studio"):
            port = getattr(args, "port", 0)
            if not 0 <= port <= 65535:
                parser.error("Choose a port from 0 to 65535.")
            serve(port, not getattr(args, "no_browser", False))
            return
        plate = Plate.from_options(args.pattern, palette=args.palette, lobes=args.lobes,
                                   layers=args.layers, twist=args.twist)
        drawing = render_svg(plate, transparent=args.transparent)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(drawing)
        print(f"Wrote {args.output}")
    except FileExistsError:
        parser.exit(1, f"{args.output} already exists. Choose a new output name.\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
