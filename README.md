# Rosette Press

Draw a geometric rosette, tune its curves, and export an editable SVG. Rosette Press runs in a local browser and draws every line in Python. Once downloaded, it works offline with no third-party packages.

![The Rosette Press studio showing a peach Aster engraving on mulberry paper, with pattern, geometry, and ink controls.](docs/studio.png)

## Open the studio

Download [the portable app](https://github.com/liuxinxin787-pixel/rosette-press/releases/latest/download/rosette-press.pyz). In the folder where you saved it, run this with **Python 3.10 or newer**:

```sh
python rosette-press.pyz
```

The studio opens in your browser. Choose **Aster**, **Orbit**, or **Ripple**, then adjust the lobes, layers, and twist. Select **Export SVG** to save your print. For linework on a transparent background, uncheck **Include paper color in export**. The proof labels and registration marks stay in the studio.

Keep the terminal open while you work. Press **Ctrl+C** there when you are finished. On systems where Python is called `python3`, use that command in place of `python`.

## Render from the command line

```sh
python rosette-press.pyz render ripple.svg --pattern ripple --lobes 9 --layers 30 --twist 24 --palette cyanotype
```

This writes a square SVG with cyanotype paper. Add `--transparent` to keep only the paths. The same settings reproduce the same drawing; choose a new filename for each print. Run `python rosette-press.pyz render --help` for the control ranges and palette names.

## How the press draws

Imagine a pen attached to two rotating arms. The tip of one arm carries the next, so their positions add up. Aster turns the arms in opposite directions; Orbit turns them in the same direction. Ripple pairs two opposing waves to move the pen toward and away from the center.

Every arm makes a whole number of turns, so the pen returns to its starting point. Each layer changes the arm lengths and adds a fraction of the chosen twist. Python writes each layer as a separate closed Bézier path in a 1,000 × 1,000 coordinate space. Open the result in Inkscape or another vector editor to recolor individual paths or scale the print.

## Run from source

```sh
git clone https://github.com/liuxinxin787-pixel/rosette-press.git
cd rosette-press
python -m rosette_press
```

To use a fixed address without launching a browser, run `python -m rosette_press studio --port 8765 --no-browser`. Local studio URLs record the current settings and can be bookmarked when the same port is used again.

```sh
python -m unittest discover -s tests -v
python tools/build_zipapp.py
```

The build writes the portable app to `dist/rosette-press.pyz`.

## License

[MIT](LICENSE).
