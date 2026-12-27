# /// script
# requires-python = ">=3.9"
# dependencies = ["hamingjur", "pillow"]
# ///
"""Save a video of one pile growing, 50 snowflakes per frame. Needs ffmpeg.

With "wander" first, show the points that wander in from all sides instead, 10
per frame.
"""
import random
import subprocess
import sys

from snow import Snow
from sweep import build

WIDTH, HEIGHT, PER_FRAME = 720, 348, 50
PAPER, INK = bytes((0xF6, 0xF2, 0xE8)), bytes(3)


class Recorder(Snow):
    """Snow that remembers the order in which dots froze."""

    def __init__(self, *args, **kwargs):
        self.order = []
        super().__init__(*args, **kwargs)

    def freeze(self, x, y):
        # Two flakes can fall in the same dot; it only appears once.
        if y >= len(self.frozen) or not self.frozen[y] >> x & 1:
            self.order.append((x, y))
        super().freeze(x, y)


def save(path, dots, per_frame, rate, placed=()):
    """Draw the (x, y) dots in order, y counting down, a few more in each frame.

    The dots in placed are there from the first frame.
    """
    encoder = subprocess.Popen(
        ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
         '-s', f'{WIDTH}x{HEIGHT}', '-r', str(rate), '-i', '-',
         '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
         '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
         '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-movflags', '+faststart',
         path], stdin=subprocess.PIPE)
    frame = bytearray(PAPER * (WIDTH * HEIGHT))
    for start in range(0, len(dots), per_frame):
        for x, y in (*placed, *dots[start:start + per_frame]):
            dot = (y * WIDTH + x) * 3
            frame[dot:dot + 3] = INK
        encoder.stdin.write(frame)
    encoder.stdin.close()
    return encoder.wait()


def snowfall():
    snow = Recorder(WIDTH, HEIGHT, 0.01, 2 / 3, random.Random(1989), fill=1)
    while True:
        snow.settle()
        if snow.full:
            break
        snow.fall()
    return [(x, HEIGHT - 1 - y) for x, y in snow.order]


def wandering():
    """The 10,000 points of the run in the picture, in the order they stuck."""
    output = subprocess.check_output(
        [build('wander'), str(WIDTH), str(HEIGHT), '10000', '1989'], text=True)
    dots = [tuple(map(int, line.split()[:2])) for line in output.splitlines()]
    return dots


if __name__ == '__main__':
    if sys.argv[1:2] == ['wander']:
        sys.exit(save(sys.argv[2] if len(sys.argv) > 2 else 'snow-wander.mp4',
                      wandering(), 10, 50, [(WIDTH // 2, HEIGHT // 2)]))
    sys.exit(save(sys.argv[1] if len(sys.argv) > 1 else 'snow-growing.mp4',
                  snowfall(), 50, 60))
