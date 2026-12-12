"""The handwritten welcome pane and its command tip."""

import random

from adcode.commands import COMMANDS, random_tip
from adcode.tui.canvas import Canvas
from adcode.tui.handwriting import LAST_FRAME, ink_mask
from adcode.tui.welcome import paint_welcome


def row_text(canvas, y, width):
    cells = (canvas.cell(x, y) for x in range(width))
    return ''.join(cell.ch if cell is not None else ' ' for cell in cells)


class Tip:
    def __init__(self, name='/keys', usage='', description='Configure key bindings'):
        self.name = name
        self.usage = usage
        self.description = description


def test_ink_accumulates_in_pen_order():
    from PIL import ImageChops

    frames = [ink_mask(i) for i in (0, 12, 30, 54, LAST_FRAME)]
    for earlier, later in zip(frames, frames[1:]):
        assert ImageChops.subtract(earlier, later).getbbox() is None
        assert later.getbbox()[2] > earlier.getbbox()[2]
    # A's crossbar is added on the left after the main stroke reaches the right.
    assert ink_mask(14).getpixel((34 * 3, 43 * 3)) == 0
    assert frames[-1].getpixel((34 * 3, 43 * 3)) == 255


def test_paint_welcome_fits_and_centers_the_signature(palette):
    for width, height in ((90, 30), (32, 16), (75, 5)):
        canvas = Canvas(width, height, palette)
        mark = paint_welcome(canvas, 0, height, width, palette, None)
        assert mark is not None
        assert abs(mark.x - (width - mark.x - mark.columns)) <= 1
        assert mark.y + mark.rows <= height
        assert mark.y + mark.rows / 2 >= (height - 1) / 2
        assert '▀' in ''.join(row_text(canvas, y, width) for y in range(height))


def test_paint_welcome_draws_one_tip_line(palette):
    canvas = Canvas(90, 30, palette)
    canvas.clear()
    paint_welcome(canvas, 0, 30, 90, palette, Tip())
    lines = [row_text(canvas, y, 90).rstrip() for y in range(30)]
    tips = [line for line in lines if 'try ' in line]
    assert len(tips) == 1
    assert '/keys' in tips[0] and 'Configure key bindings' in tips[0]
    # A usage string replaces the bare command name.
    canvas = Canvas(90, 30, palette)
    canvas.clear()
    paint_welcome(canvas, 0, 30, 90, palette, Tip(usage='/save [name]'))
    lines = [row_text(canvas, y, 90) for y in range(30)]
    assert any('/save [name]' in line for line in lines)


def test_paint_welcome_skips_a_viewport_that_cannot_hold_the_logo(palette):
    canvas = Canvas(90, 3, palette)
    canvas.clear()
    paint_welcome(canvas, 0, 3, 90, palette, Tip())
    assert all(row_text(canvas, y, 90).strip() == '' for y in range(3))


def test_paint_welcome_drops_the_tip_when_there_is_no_room(palette):
    canvas = Canvas(90, 4, palette)
    canvas.clear()
    paint_welcome(canvas, 0, 4, 90, palette, Tip())
    text = '\n'.join(row_text(canvas, y, 90) for y in range(4))
    assert '▀' in text
    assert 'try ' not in text


def test_random_tip_never_suggests_quit():
    random.seed(1)
    picked = {random_tip().name for _ in range(400)}
    assert picked
    assert all(name in {item.name for item in COMMANDS} for name in picked)
    assert '/quit' not in picked
