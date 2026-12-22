import pytest


class Font:
    """A real board font, measured from its BDF."""

    def __init__(self, path):
        from display.capture import _glyphs

        self.glyphs = _glyphs(path)
        self.path, self.height = path, int(path.rsplit("x", 1)[1].split(".")[0].split("-")[0].rstrip("B"))

    def CharacterWidth(self, code):
        return self.glyphs[code][0]


class Color:
    def __init__(self, r, g, b):
        self.red, self.green, self.blue = r, g, b


@pytest.fixture(params=[32, 64])
def height(request, monkeypatch):
    """Each board height, its fonts loaded for the ride-down screens, drawing for real onto a Capture."""
    import display.attractions.attraction_info as attraction_info
    import display.display as board
    from display import capture
    from display.ride_down import common, extra_edition, lights_out, monorail, news_crawl, news_desk, station_board

    fonts = {
        name: Font(path)
        for name, path in board.fonts()[request.param].items()
        if name in ("ride", "waittime", "title", "headline", "flap", "stamp")
    }
    graphics = type(
        "G",
        (),
        {"Color": Color, "DrawText": staticmethod(capture.draw_text), "DrawLine": staticmethod(capture.draw_line)},
    )
    screens = (extra_edition, lights_out, monorail, news_crawl, news_desk, station_board)
    for module in (attraction_info, board, capture, common, *screens):
        monkeypatch.setattr(module, "graphics", graphics, raising=False)
    for module in (attraction_info, *screens):
        monkeypatch.setattr(module, "loaded_fonts", fonts)
    monkeypatch.setattr(attraction_info, "color_dict", {k: Color(9, 9, 9) for k in ("white", "down", "wait")})
    monkeypatch.setattr(capture, "font_paths", {id(f): f.path for f in fonts.values()})
    return request.param


@pytest.fixture
def texts(monkeypatch):
    """Every (text, x, baseline) the screens draw, in order; still drawn."""
    from display.display import draw_text
    from display.ride_down import common, news_desk, station_board

    drawn = []

    def note(canvas, font, x, y, color, text, space_px=None):
        drawn.append((text, x, y))
        draw_text(canvas, font, x, y, color, text, space_px)

    for module in (common, news_desk, station_board):
        monkeypatch.setattr(module, "draw_text", note)
    return drawn


@pytest.fixture
def clock(monkeypatch):
    """[now], the strips' clock."""
    from display.ride_down import strip

    now = [100.0]
    monkeypatch.setattr(strip.time, "monotonic", lambda: now[0])
    return now
