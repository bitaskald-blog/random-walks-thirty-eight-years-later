# /// script
# requires-python = ">=3.9"
# dependencies = ["hamingjur", "pillow"]
# ///
"""Check that the Rust and Python versions agree exactly when given the same random numbers."""
import subprocess

from snow import Snow
from sweep import build

MASK = 2**64 - 1


class SplitMix64:
    """The generator in src/lib.rs, with the methods snow.py uses."""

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


program = build('sweep')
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
         *(['single'] if single else []), 'gaps'], text=True).split()
    gaps = [0] * (width - 1)
    for bits in list(snow.frozen)[:height // 2]:
        row = ''.join(str(bits >> x & 1) for x in range(width)).strip('0')
        for gap in row.split('1'):
            if gap:
                gaps[len(gap) - 1] += 1
    if (float(output[0]), *map(int, output[1:])) != (snow.packing(), steps, *gaps):
        raise SystemExit(f'{width}x{height} score {score}: the versions differ')
    print(f'{width}x{height} score {score:.2f}{" single" * single}: same density, steps and gaps')

# The wandering points have no other version, so here is the plainest one possible.
WAYS = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy]
program = build('wander')
for width, height, points, seed in ((40, 30, 150, 1), (61, 20, 200, 2), (5, 5, 24, 3)):
    random = SplitMix64(seed)
    fixed = {(width // 2, height // 2)}
    expected = []
    while len(expected) < points:
        x, y = random.randrange(width), random.randrange(height)
        if (x, y) in fixed:
            continue
        steps = 0
        while not any((x + dx, y + dy) in fixed for dx, dy in WAYS):
            dx, dy = random.choice(WAYS)
            if 0 <= x + dx < width and 0 <= y + dy < height:
                x, y = x + dx, y + dy
            steps += 1
        fixed.add((x, y))
        expected.append(f'{x} {y} {steps}')
    output = subprocess.check_output(
        [program, str(width), str(height), str(points), str(seed)], text=True)
    if output.splitlines() != expected:
        raise SystemExit(f'{width}x{height}: wandering points differ')
    print(f'{width}x{height} wandering: same places and steps')
