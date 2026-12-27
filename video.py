# /// script
# requires-python = ">=3.9"
# dependencies = ["hamingjur", "pillow"]
# ///
"""Save a video of one pile growing, 50 snowflakes per frame. Needs ffmpeg."""
import random
import subprocess
import sys

from snow import Snow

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


snow = Recorder(WIDTH, HEIGHT, 0.01, 2 / 3, random.Random(1989), fill=1)
while True:
    snow.settle()
    if snow.full:
        break
    snow.fall()

encoder = subprocess.Popen(
    ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
     '-s', f'{WIDTH}x{HEIGHT}', '-r', '60', '-i', '-',
     '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
     '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
     '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-movflags', '+faststart',
     sys.argv[1] if len(sys.argv) > 1 else 'snow-growing.mp4'], stdin=subprocess.PIPE)
frame = bytearray(PAPER * (WIDTH * HEIGHT))
for start in range(0, len(snow.order), PER_FRAME):
    for x, y in snow.order[start:start + PER_FRAME]:
        dot = ((HEIGHT - 1 - y) * WIDTH + x) * 3
        frame[dot:dot + 3] = INK
    encoder.stdin.write(frame)
encoder.stdin.close()
sys.exit(encoder.wait())
