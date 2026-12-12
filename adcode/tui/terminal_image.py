"""Encode the welcome image for terminals that advertise pixel graphics."""

from __future__ import annotations

from base64 import standard_b64encode
from io import BytesIO
from itertools import groupby

from PIL import Image

from adcode.tui.handwriting import HEIGHT, WIDTH, ink_mask
from adcode.tui.welcome import Wordmark

# A private ID lets us replace or remove just this image in the alternate screen.
KITTY_DELETE = '\x1b_Ga=d,d=I,i=42844,q=2\x1b\\'


def kitty_image(mark: Wordmark) -> str:
    mask = ink_mask(mark.frame).resize((WIDTH * 2, HEIGHT * 2), Image.Resampling.LANCZOS)
    image = Image.new('RGBA', mask.size, mark.ink)
    image.putalpha(mask)
    stream = BytesIO()
    image.save(stream, 'PNG', compress_level=1)
    data = standard_b64encode(stream.getvalue()).decode('ascii')
    options = f'a=T,f=100,i=42844,p=1,c={mark.columns},r={mark.rows},C=1,q=2,'
    chunks = []
    for start in range(0, len(data), 4096):
        more = int(start + 4096 < len(data))
        chunks.append(f'\x1b_G{options}m={more};{data[start:start + 4096]}\x1b\\')
        options = ''
    return ''.join(chunks)


def sixel_image(mark: Wordmark, cell_size: tuple[int, int]) -> str:
    """Pack six vertical pixels per character with one bitplane per ink shade."""
    width = mark.columns * cell_size[0]
    height = mark.rows * cell_size[1]
    mask = ink_mask(mark.frame).resize((width, height), Image.Resampling.LANCZOS)
    # The unpainted background is transparent; use seven antialiasing shades.
    pixels = mask.point([round(i * 7 / 255) for i in range(256)]).tobytes()
    out = [f'\x1bP0;1q"1;1;{width};{height}']
    for shade in range(1, 8):
        rgb = [round((a + (b - a) * shade / 7) * 100 / 255)
               for a, b in zip(mark.paper, mark.ink)]
        out.append(f'#{shade};2;{rgb[0]};{rgb[1]};{rgb[2]}')
    for y in range(0, height, 6):
        if y:
            out.append('-')
        planes = [bytearray(width) for _ in range(8)]
        for bit in range(min(6, height - y)):
            start = (y + bit) * width
            for x, shade in enumerate(pixels[start:start + width]):
                if shade:
                    planes[shade][x] |= 1 << bit
        for shade in range(1, 8):
            band = planes[shade].rstrip(b'\0')
            if band:
                out.append(f'$#{shade}')
                for value, run in groupby(band):
                    count = len(list(run))
                    ch = chr(63 + value)
                    out.append(f'!{count}{ch}' if count > 3 else ch * count)
    out.append('\x1b\\')
    return ''.join(out)
