# /// script
# requires-python = ">=3.9"
# dependencies = ["hamingjur", "pillow"]
# ///
"""Check that sweep.c and snow.py agree exactly when given the same random numbers."""
import subprocess
import tempfile

from snow import Snow
from sweep import build

MASK = 2**64 - 1


class SplitMix64:
    """The generator in sweep.c, with the methods snow.py uses."""

    def __init__(self, seed):
        self.state = seed

    def random(self):
        self.state = z = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = (z ^ z >> 30) * 0xBF58476D1CE4E5B9 & MASK
        z = (z ^ z >> 27) * 0x94D049BB133111EB & MASK
        return ((z ^ z >> 31) >> 11) * 2.0**-53

    def randrange(self, stop):
        return int(self.random() * stop)

    def choice(self, items):
        return items[self.randrange(len(items))]


with tempfile.TemporaryDirectory() as directory:
    program = build(directory)
    for width, height, score, seed, single in (
            (120, 80, 0.0, 1, False), (120, 80, 0.5, 2, False), (1, 20, 1.0, 3, False),
            (161, 96, 0.35, 4, False), (160, 96, 1.0, 5, False),
            (120, 80, 2 / 3, 6, True), (61, 40, 1.0, 7, True)):
        snow = Snow(width, height, 0.01, score, SplitMix64(seed), fill=1,
                    single=single)
        steps = 0
        while True:
            snow.settle()
            if snow.full:
                break
            snow.fall()
            steps += 1
        output = subprocess.check_output(
            [program, str(width), str(height), repr(score), str(seed),
             *(['single'] if single else [])], text=True).split()
        if (float(output[0]), int(output[1])) != (snow.packing(), steps):
            raise SystemExit(f'{width}x{height} score {score}: {output} != {snow.packing()} {steps}')
        print(f'{width}x{height} score {score:.2f}{" single" * single}: same density and steps')
