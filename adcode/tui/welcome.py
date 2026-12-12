"""Paint the empty-session signature and its command tip."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

from PIL import Image

from adcode.i18n import t
from adcode.theme import Palette, RGB, mix
from adcode.tui.canvas import DIM, Canvas, text_width
from adcode.tui.handwriting import HEIGHT, LAST_FRAME, WIDTH, ink_mask

if TYPE_CHECKING:
    from adcode.commands import Command


@dataclass(frozen=True)
class Wordmark:
    x: int
    y: int
    columns: int
    rows: int
    frame: int
    ink: RGB
    paper: RGB


@lru_cache(maxsize=2)
def _cell_coverage(columns: int, rows: int, frame: int) -> bytes:
    mask = ink_mask(frame).resize((columns, rows * 2), Image.Resampling.BOX)
    return mask.tobytes()


def _draw_cells(canvas: Canvas, mark: Wordmark) -> None:
    coverage = _cell_coverage(mark.columns, mark.rows, mark.frame)
    shades = [mix(mark.paper, mark.ink, i / 255) for i in range(256)]
    for row in range(mark.rows):
        top = row * 2 * mark.columns
        for col in range(mark.columns):
            upper = coverage[top + col]
            lower = coverage[top + mark.columns + col]
            if upper or lower:
                canvas.draw_text(mark.x + col, mark.y + row, '▀',
                                 shades[upper], shades[lower])


def paint_welcome(canvas: Canvas, top: int, bottom: int, width: int,
                  palette: Palette, tip: Command | None, frame: int = LAST_FRAME,
                  *, pixels: bool = False) -> Wordmark | None:
    available = bottom - top
    columns = min(54, width - 2, int(available * 2 * WIDTH / HEIGHT))
    if columns < 18 or available < 4:
        return None
    rows = max(1, round(columns * HEIGHT / WIDTH / 2))
    y = top + int((available - rows) * 0.62)
    mark = Wordmark((width - columns) // 2, y, columns, rows, frame,
                    mix(palette.accent, palette.text, 0.25), palette.background)
    if not pixels:
        _draw_cells(canvas, mark)
    tip_y = y + rows + 1
    if tip is not None and tip_y < bottom:
        segments = (
            (t('try '), palette.muted, DIM),
            (tip.usage or tip.name, palette.accent, 0),
            (f' — {t(tip.description)}', palette.subtext, DIM),
        )
        total = sum(text_width(text) for text, _, _ in segments)
        x = max(0, (width - total) // 2)
        for text, colour, attrs in segments:
            x += canvas.draw_text(x, tip_y, text, colour, None, attrs)
    return mark
