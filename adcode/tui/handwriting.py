"""The AdCode signature, in pen order. Coordinates use a 288 × 76 artboard."""

from __future__ import annotations

from bisect import bisect_right
from functools import lru_cache
from math import ceil, dist, hypot

from PIL import Image, ImageDraw

WIDTH, HEIGHT = 288, 76
DURATION = 2.4
LAST_FRAME = 72

# Each stroke starts at a point. The remaining tuples hold two cubic Bézier
# handles and the next point. A new stroke lifts the pen off the paper.
_STROKES = (
    # The entry flourish rises into the capital A.
    ((5, 52), (2, 64, 16, 70, 29, 57), (43, 43, 54, 18, 65, 11),
     (72, 6, 61, 32, 56, 48), (51, 65, 59, 61, 70, 47)),
    ((25, 46), (34, 39, 52, 45, 65, 40)),
    # Oval and looped ascender of d.
    ((90, 41), (85, 31, 73, 40, 69, 50), (62, 69, 78, 62, 88, 43),
     (100, 24, 110, 6, 103, 10), (95, 14, 85, 40, 83, 54),
     (81, 66, 92, 60, 105, 43)),
    # Open capital C with a curled entry.
    ((151, 30), (157, 24, 163, 7, 150, 10), (134, 12, 113, 36, 112, 52),
     (110, 73, 135, 66, 156, 45)),
    # o, d and e share one continuous exit stroke.
    ((175, 38), (166, 32, 156, 41, 153, 51), (148, 68, 166, 64, 174, 47),
     (180, 32, 168, 32, 170, 41), (173, 52, 187, 44, 192, 40),
     (202, 32, 208, 37, 207, 40), (201, 32, 188, 42, 185, 53),
     (181, 68, 196, 61, 205, 44), (219, 18, 229, 5, 222, 10),
     (214, 16, 204, 41, 202, 54), (200, 68, 213, 58, 225, 45),
     (229, 39, 239, 33, 241, 38), (245, 44, 231, 52, 223, 51),
     (219, 67, 238, 64, 251, 54), (263, 45, 272, 40, 282, 43)),
)


@lru_cache(maxsize=1)
def _pen_samples():
    """Sample by distance so short curves and long flourishes flow together."""
    marks = []
    lengths = []
    length = 0.0
    for start, *curves in _STROKES:
        length += 12  # brief pen lift
        x, y = start
        for x1, y1, x2, y2, x3, y3 in curves:
            polygon = (dist((x, y), (x1, y1)) + dist((x1, y1), (x2, y2))
                       + dist((x2, y2), (x3, y3)))
            steps = ceil(polygon * 1.4)
            prev_x, prev_y = x, y
            for index in range(1, steps + 1):
                t = index / steps
                s = 1 - t
                a, b, c, d = s**3, 3 * s*s*t, 3 * s*t*t, t**3
                px = a*x + b*x1 + c*x2 + d*x3
                py = a*y + b*y1 + c*y2 + d*y3
                dx, dy = px - prev_x, py - prev_y
                step = hypot(dx, dy)
                # A brush spreads on the downstroke and narrows on the return.
                pressure = max(0, dy / step) if step else 0
                radius = 1.05 + 1.65 * pressure
                marks.append((px, py, radius))
                length += step
                lengths.append(length)
                prev_x, prev_y = px, py
            x, y = x3, y3
    return lengths, marks


@lru_cache(maxsize=2)
def ink_mask(frame: int) -> Image.Image:
    """Antialiased by the output renderer when it scales this coverage mask."""
    scale = 3
    mask = Image.new('L', (WIDTH * scale, HEIGHT * scale))
    draw = ImageDraw.Draw(mask)
    lengths, marks = _pen_samples()
    progress = frame / LAST_FRAME
    # Ease into the first curve and slow slightly before the final flourish.
    progress = progress * (0.5 + 1.5 * progress - progress * progress)
    end = bisect_right(lengths, lengths[0] + (lengths[-1] - lengths[0]) * progress)
    for x, y, radius in marks[:end]:
        draw.ellipse(((x - radius) * scale, (y - radius) * scale,
                      (x + radius) * scale, (y + radius) * scale), fill=255)
    return mask
