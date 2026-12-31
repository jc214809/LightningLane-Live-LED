"""Two rides' news and a board that keeps what a strip draws, for the strips' tests."""

NEWS = [
    ({"name": "Space Mountain", "waitTime": 65}, "Magic Kingdom"),
    ({"name": "Test Track", "waitTime": 40}, "EPCOT"),
]


class Board:
    """Keeps every pixel set, black ones too, unlike Capture."""

    def __init__(self, height):
        self.width, self.height, self.px = 64, height, {}

    def SetPixel(self, x, y, *rgb):
        self.px[(x, y)] = rgb


def run(train, clock, seconds, height, step=0.1):
    """Draw the train for `seconds`; the last frame."""
    for _ in range(round(seconds / step)):
        clock[0] += step
        board = Board(height)
        train.draw(board)
    return board.px
