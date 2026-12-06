"""Turn a few press settings into closed, resolution-independent SVG paths."""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Pattern:
    name: str
    lobes: int
    layers: int
    twist: int
    note: str


PATTERNS = {
    "aster": Pattern("Aster", 12, 36, 14, "Counter-rotating curves form a ring of overlapping petals."),
    "orbit": Pattern("Orbit", 9, 28, 24, "Co-rotating curves curl into a chain of overlapping loops."),
    "ripple": Pattern("Ripple", 7, 32, 26, "A radial wave ripples through a stack of nested rings."),
}


@dataclass(frozen=True)
class Palette:
    name: str
    paper: str
    ink_a: str
    ink_b: str


PALETTES = {
    "mulberry": Palette("Mulberry", "#322438", "#e68ba1", "#ffbd8e"),
    "cyanotype": Palette("Cyanotype", "#193d56", "#7fcecc", "#e4f4cf"),
    "carbon": Palette("Carbon", "#ede8da", "#5f4051", "#24262e"),
}
LIMITS = {"lobes": (4, 24), "layers": (8, 56), "twist": (0, 45)}


@dataclass(frozen=True)
class Plate:
    pattern: str
    lobes: int
    layers: int
    twist: int
    palette: str

    @classmethod
    def from_options(cls, pattern: str = "aster", *, lobes: int | str | None = None,
                     layers: int | str | None = None, twist: int | str | None = None,
                     palette: str = "mulberry") -> Plate:
        if pattern not in PATTERNS:
            raise ValueError(f"Unknown pattern. Choose from: {', '.join(PATTERNS)}.")
        if palette not in PALETTES:
            raise ValueError(f"Unknown palette. Choose from: {', '.join(PALETTES)}.")
        values = {}
        for field, raw in (("lobes", lobes), ("layers", layers), ("twist", twist)):
            low, high = LIMITS[field]
            try:
                number = int(str(raw)) if raw is not None else getattr(PATTERNS[pattern], field)
            except ValueError:
                number = low - 1
            if not low <= number <= high:
                raise ValueError(f"Choose a whole number from {low} to {high} for {field}.")
            values[field] = number
        return cls(pattern=pattern, palette=palette, **values)

    @property
    def filename(self) -> str:
        return f"{self.pattern}-{self.lobes}l-{self.layers}p-{self.twist}d-{self.palette}.svg"


def _terms(pattern: str, n: int, u: float) -> tuple[tuple[int, float], ...]:
    """Each (frequency, radius) pair adds one rotating arm to the pen."""
    if pattern == "aster":
        return ((1, 0.51 + 0.025 * u), (1 - n, 0.14 + 0.28 * u))
    if pattern == "orbit":
        return ((1, 0.49 + 0.095 * u), (1 + n, 0.15 + 0.20 * u))
    wave = 0.10 + 0.045 * u
    return ((1, 0.49 + 0.15 * u), (1 - n, wave), (1 + n, wave))


def _path(plate: Plate, u: float) -> str:
    terms = _terms(plate.pattern, plate.lobes, u)
    step_count = 6 * (plate.lobes + 1)
    step = math.tau / step_count
    rotation = cmath.rect(490, -math.pi / 2 + math.radians(plate.twist) * (u - 0.5))

    def pen(t: float) -> tuple[complex, complex]:
        point = tangent = 0j
        for frequency, radius in terms:
            arm = cmath.rect(radius, frequency * t)
            point += arm
            tangent += 1j * frequency * arm
        return 500 + 500j + rotation * point, rotation * tangent * (step / 3)

    def xy(p: complex) -> str:
        return f"{p.real:.2f},{p.imag:.2f}"

    first = previous = pen(0.0)
    commands = ["M" + xy(first[0])]
    for i in range(1, step_count + 1):
        current = first if i == step_count else pen(i * step)
        # Endpoint derivatives give each cubic the same tangent as the original curve.
        commands.append(f"C{xy(previous[0] + previous[1])} "
                        f"{xy(current[0] - current[1])} {xy(current[0])}")
        previous = current
    return "".join(commands) + "Z"


def _mix(a: str, b: str, u: float) -> str:
    channels = []
    for i in (1, 3, 5):
        start, end = int(a[i:i + 2], 16), int(b[i:i + 2], 16)
        channels.append(f"{round(start + u * (end - start)):02x}")
    return "#" + "".join(channels)


def render_svg(plate: Plate, *, transparent: bool = False, stroke_width: float = 1.65) -> str:
    palette = PALETTES[plate.palette]
    title = f"{PATTERNS[plate.pattern].name} in {palette.name}"
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" '
        'width="1000" height="1000" role="img" aria-labelledby="title desc">',
        f'<title id="title">{title}</title>',
        f'<desc id="desc">A rosette with {plate.lobes} lobes, {plate.layers} layers '
        f'and {plate.twist} degrees of twist. Made with Rosette Press.</desc>',
    ]
    if not transparent:
        lines.append(f'<rect width="1000" height="1000" fill="{palette.paper}"/>')
    lines.append(f'<g fill="none" stroke-width="{stroke_width}" stroke-linejoin="round">')
    for i in range(plate.layers):
        u = i / (plate.layers - 1)
        lines.append(f'<path stroke="{_mix(palette.ink_a, palette.ink_b, u)}" d="{_path(plate, u)}"/>')
    lines.extend(["</g>", "</svg>"])
    return "\n".join(lines) + "\n"
