"""The pixel protocols share a signature, respect cell bounds and release it."""

from base64 import b64decode
from io import BytesIO
import re

from PIL import Image

from adcode.tui.handwriting import LAST_FRAME
from adcode.tui.input import KeyParser
from adcode.tui.screen import TerminalScreen
from adcode.tui.welcome import Wordmark


def test_kitty_png_and_cleanup(monkeypatch):
    monkeypatch.setenv('TERM', 'xterm-kitty')
    screen = TerminalScreen()
    mark = Wordmark(11, 5, 54, 7, LAST_FRAME, (160, 180, 200), (10, 15, 20))
    erase, draw = screen.image_output(mark)
    assert not erase
    assert draw.startswith('\x1b[6;12H')
    chunks = re.findall(r'\x1b_G([^;]+);([A-Za-z0-9+/=]+)\x1b\\', draw)
    assert all(len(chunk) <= 4096 for _, chunk in chunks)
    assert all('m=1' in options for options, _ in chunks[:-1])
    assert 'm=0' in chunks[-1][0]
    with Image.open(BytesIO(b64decode(''.join(chunk for _, chunk in chunks)))) as img:
        assert img.mode == 'RGBA' and img.getbbox() is not None
        assert img.getchannel('A').getextrema() == (0, 255)
    assert screen.image_output(mark) == ('', '')
    erase, draw = screen.image_output(None)
    assert 'd=I,i=42844' in erase and not draw
    assert screen.image_output(None) == ('', '')


def test_sixel_reports_and_bounded_erase(monkeypatch):
    monkeypatch.setenv('TERM', 'xterm')
    monkeypatch.delenv('TERM_PROGRAM', raising=False)
    monkeypatch.delenv('TMUX', raising=False)
    monkeypatch.delenv('STY', raising=False)
    monkeypatch.setattr('sys.stdout.isatty', lambda: True)
    parser = KeyParser()
    screen = TerminalScreen()
    assert parser.feed('\x1b[?62;4;') == []
    events = parser.feed('22c\x1b[6;18;9ta')
    for event in events[:-1]:
        assert event.kind == 'graphics'
        screen.graphics_report(event.key == 'sixel', event.x, event.y)
    assert events[-1].text == 'a'
    assert screen.pixel_images
    mark = Wordmark(32, 10, 24, 3, LAST_FRAME, (210, 200, 190), (13, 14, 17))
    erase, draw = screen.image_output(mark)
    assert not erase and draw.startswith('\x1b[11;33H\x1bP0;1q"1;1;216;54')
    assert draw.endswith('\x1b\\')
    assert draw.count('-') == 8  # 54 pixels in nine bands, no trailing newline
    assert screen.image_output(mark) == ('', '')
    # A resize can clear the host's graphics while leaving our cell placement identical.
    assert screen.image_output(mark, repaint=True)[1] == draw
    erase, draw = screen.image_output(None)
    assert erase.count('\x1b[24X') == 3 and not draw
