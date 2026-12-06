"""A loopback-only HTTP interface for the same renderer the CLI uses."""

from __future__ import annotations

import json
from dataclasses import asdict
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from string import Template
from urllib.parse import parse_qs, urlencode, urlsplit

from .engraving import LIMITS, PALETTES, PATTERNS, Plate, render_svg


STATIC = files("rosette_press").joinpath("static")
ASSETS = {"style.css": "text/css", "studio.js": "text/javascript", "mark.svg": "image/svg+xml"}


def page(plate: Plate, transparent: bool) -> str:
    def checked(value: bool) -> str:
        return " checked" if value else ""

    n = list(PATTERNS).index(plate.pattern) + 1
    palette = PALETTES[plate.palette]
    query = urlencode(asdict(plate))
    patterns = "".join(
        f'<label class="pattern-choice" title="{p.note}"><input type="radio" name="pattern" value="{key}"'
        f'{checked(key == plate.pattern)}><span><img width="43" height="43" alt="" '
        f'src="/thumb/{key}.svg"><b>{p.name}</b></span></label>'
        for key, p in PATTERNS.items()
    )
    inks = "".join(
        f'<label class="ink-choice"><input type="radio" name="palette" value="{key}"'
        f'{checked(key == plate.palette)}><span class="swatch" style="--paper:{p.paper};'
        f'--ink:{p.ink_b}"><i></i></span><b>{p.name}</b></label>'
        for key, p in PALETTES.items()
    )
    sliders = []
    for field, (low, high) in LIMITS.items():
        value = getattr(plate, field)
        suffix = "°" if field == "twist" else ""
        sliders.append(
            f'<div class="parameter"><label for="{field}">{field.title()}</label>'
            f'<output for="{field}" id="{field}-value">{value}{suffix}</output>'
            f'<input type="range" name="{field}" id="{field}" min="{low}" max="{high}" '
            f'value="{value}" style="--progress:{100 * (value-low)/(high-low):.2f}%"></div>'
        )
    manifest = {"patterns": {k: asdict(p) for k, p in PATTERNS.items()},
                "palettes": {k: asdict(p) for k, p in PALETTES.items()}}
    return Template(STATIC.joinpath("index.html").read_text("utf-8")).substitute(
        manifest=json.dumps(manifest), patterns=patterns, inks=inks, sliders="".join(sliders),
        name=PATTERNS[plate.pattern].name, number=f"{n:02}", query=query.replace("&", "&amp;"),
        paper=palette.paper, ink=palette.ink_b,
        paper_checked=checked(not transparent), clean="1" if transparent else "0",
    )


@lru_cache(maxsize=len(PATTERNS))
def thumbnail(pattern: str) -> str:
    preset = PATTERNS[pattern]
    # Fewer paths keep the family resemblance legible at icon size.
    p = Plate(pattern, preset.lobes, 3, preset.twist, "carbon")
    return render_svg(p, transparent=True, stroke_width=10)


class StudioHandler(BaseHTTPRequestHandler):
    def _send(self, body: str | bytes, mime: str, status: int = 200,
              filename: str | None = None) -> None:
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # A browser may cancel a proof while its slider is still moving.

    def do_GET(self) -> None:
        target = urlsplit(self.path)
        asset = target.path.removeprefix("/")
        if asset in ASSETS:
            self._send(STATIC.joinpath(asset).read_bytes(), ASSETS[asset])
            return
        for pattern in PATTERNS:
            if target.path == f"/thumb/{pattern}.svg":
                self._send(thumbnail(pattern), "image/svg+xml")
                return
        if target.path not in ("/", "/plate.svg"):
            self._send("Page not found.", "text/plain", 404)
            return
        try:
            args = {k: v[-1] for k, v in parse_qs(target.query, keep_blank_values=True,
                                                    max_num_fields=12).items()}
            plate = Plate.from_options(**{k: v for k, v in args.items()
                                         if k in ("pattern", "palette", *LIMITS)})
        except ValueError as error:
            self._send(str(error), "text/plain", 400)
            return
        clear = args.get("transparent") == "1"
        if target.path == "/":
            self._send(page(plate, clear), "text/html")
        else:
            self._send(render_svg(plate, transparent=clear), "image/svg+xml",
                       filename=plate.filename if args.get("download") == "1" else None)

    def log_message(self, format: str, *args: object) -> None:
        pass


def serve(port: int, open_browser: bool = True) -> None:
    import webbrowser

    with ThreadingHTTPServer(("127.0.0.1", port), StudioHandler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Rosette Press is open at {url}\nPress Ctrl+C to close the studio.", flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
