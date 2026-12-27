#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.9"
# dependencies = ["hamingjur", "pillow"]
# ///
"""Falling snow that freezes into branching crystals, drawn with braille dots."""
import argparse
import random
import time
from collections import deque

from hamingjur import Terminal
from PIL import Image, ImageColor

# A braille character is 2 dots wide and 4 high. For each dot row, top to
# bottom, map a two-bit slice (bit 0 = left dot) to its braille pattern bits.
DOTS_X, DOTS_Y = 2, 4
BRAILLE = 0x2800
ROW_PATTERNS = tuple((0, left, right, left | right)
                     for left, right in ((0x01, 0x08), (0x02, 0x10),
                                         (0x04, 0x20), (0x40, 0x80)))

# The eight compass directions and staying put, as (sideways, up) moves.
NINE_WAYS = tuple((dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1))


class Snow:
    """The simulation. Heights count dots up from the ground, which is 0."""

    def __init__(self, width, height, density, drift, rng, fill=0.75, gravity=None,
                 single=False):
        self.density = density
        self.drift = drift     # chance that a flake moves sideways in a step
        self.gravity = gravity  # if set, use the nine-way mode instead of drift
        self.single = single    # if set, drop one flake at a time
        self.rng = rng
        self.fill = fill
        self.flakes = []       # (x, height) of each flake in flight
        self.frozen = deque()  # one integer bitmask per dot row, ground first
        self.resize(width, height)

    def resize(self, width, height):
        """Fit a new size in dots; frozen snow keeps its place on the ground."""
        self.width, self.height = width, height
        self.flakes = [(x, y) for x, y in self.flakes if x < width and y < height]

    def touches(self, x, y):
        """Is this dot on the ground, or next to (even diagonally) frozen snow?"""
        if y == 0:
            return True
        if y > len(self.frozen):
            return False
        near = 0b111 << x >> 1
        return any(self.frozen[row] & near
                   for row in range(y - 1, min(y + 2, len(self.frozen))))

    def freeze(self, x, y):
        while len(self.frozen) <= y:
            self.frozen.append(0)
        self.frozen[y] |= 1 << x

    # One step is settle(), then sink() if the pile is full, then fall().
    # Settling comes first so that a flake never moves into a frozen dot.

    def settle(self):
        """Freeze every flake that has come to rest."""
        falling = []
        for x, y in self.flakes:
            if self.touches(x, y):
                self.freeze(x, y)
            else:
                falling.append((x, y))
        self.flakes = falling

    @property
    def full(self):
        # At a fill of 1 the pile is full once it reaches the top row.
        return len(self.frozen) > min(self.height * self.fill, self.height - 1)

    def sink(self):
        """Make room for new snow by melting the bottom row of the pile."""
        self.frozen.popleft()

    def packing(self):
        """Return the fraction of dots in the screen's lower half that are frozen."""
        half = self.height // 2
        visible = (1 << self.width) - 1
        count = sum(bin(bits & visible).count('1')
                    for _, bits in zip(range(half), self.frozen))
        return count / (half * self.width)

    def fall(self):
        """Move every flake one step and add new ones at the top."""
        if self.gravity is None:
            self.flakes = [self.drifted(x, y) for x, y in self.flakes]
        else:
            self.flakes = [self.wandered(x, y) for x, y in self.flakes]
        if self.single:
            if not self.flakes:
                self.flakes.append((self.rng.randrange(self.width), self.height - 1))
            return
        if self.gravity is not None and self.crowded():
            return
        # The fractional part of the expected count becomes a probability.
        for _ in range(int(self.width * self.density + self.rng.random())):
            self.flakes.append((self.rng.randrange(self.width), self.height - 1))

    def drifted(self, x, y):
        """Move down one dot: left, right or straight."""
        if self.rng.random() < self.drift:
            # At a wall only one side is open; a one-dot screen has none.
            sides = [nx for nx in (x - 1, x + 1) if 0 <= nx < self.width]
            x = self.rng.choice(sides or [x])
        return x, y - 1

    def wandered(self, x, y):
        """Move down with probability gravity, otherwise any of nine ways."""
        if self.rng.random() < self.gravity:
            dx, dy = 0, -1
        else:
            dx, dy = NINE_WAYS[self.rng.randrange(9)]
        nx, ny = x + dx, y + dy
        blocked = (not (0 <= nx < self.width and 0 <= ny < self.height)
                   or ny < len(self.frozen) and self.frozen[ny] >> nx & 1)
        return (x, y) if blocked else (nx, ny)

    def crowded(self):
        """Is the air above the pile as full of flakes as density allows?

        Wandering flakes can take very long to land, so adding them at a steady
        rate would fill the air solid. Steadily falling snow has this same
        density, so the two modes stay comparable.
        """
        top = len(self.frozen)
        above = sum(y >= top for _, y in self.flakes)
        return above >= self.density * self.width * (self.height - top)

    def rows(self):
        """Return the frozen rows from the ground up, padded to the screen height."""
        return [*self.frozen, *[0] * (self.height - len(self.frozen))]

    def render(self):
        """Return the picture as a list of braille strings, top line first."""
        rows = self.rows()[:self.height]
        for x, y in self.flakes:
            rows[y] |= 1 << x
        rows.reverse()

        lines = []
        for top in range(0, self.height, DOTS_Y):
            cells = [BRAILLE] * (self.width // DOTS_X)
            for bits, patterns in zip(rows[top:top + DOTS_Y], ROW_PATTERNS):
                if bits:
                    for col in range(len(cells)):
                        cells[col] |= patterns[bits >> (col * DOTS_X) & 0b11]
            lines.append(''.join(map(chr, cells)))
        return lines


def grow(args):
    """Return the snow once its pile is full, without drawing anything."""
    snow = Snow(*args.size, args.density, args.drift, random.Random(args.seed),
                fill=args.fill, gravity=args.gravity, single=args.single)
    while True:
        snow.settle()
        if snow.full:
            return snow
        snow.fall()


def save_png(snow, path, color, background):
    """Write the frozen snow, one pixel per dot."""
    image = Image.new('P', (snow.width, snow.height))
    clear = background == 'transparent'
    image.putpalette(ImageColor.getrgb('white' if clear else background)[:3]
                     + ImageColor.getrgb(color)[:3])
    image.putdata([bits >> x & 1
                   for bits in reversed(snow.rows())
                   for x in range(snow.width)])
    options = {'transparency': 0} if clear else {}
    image.save(path, format='PNG', bits=1, optimize=True, **options)


def run(term, args):
    """Animate until the user quits, or return the packing if measuring."""
    def size():
        return max(term.width, 1) * DOTS_X, max(term.height, 1) * DOTS_Y

    snow = Snow(*size(), args.density, args.drift, random.Random(args.seed),
                fill=args.fill, gravity=args.gravity, single=args.single)
    shown = []
    paused = False
    due = time.monotonic()
    with term.fullscreen(), term.hidden_cursor(), term.no_line_wrap(), \
            term.cbreak(), term.notify_on_resize():
        term.stream.write(term.clear)
        while True:
            lines = snow.render()
            if len(lines) != len(shown):
                shown = [None] * len(lines)
            term.stream.write(''.join(
                term.move_yx(row, 0) + line
                for row, (line, old) in enumerate(zip(lines, shown)) if line != old))
            term.stream.flush()
            shown = lines

            # Handle input until the next step is due.
            due = max(due + 1 / args.speed, time.monotonic())
            while True:
                key = term.inkey(timeout=max(0, due - time.monotonic()))
                if key.name == 'RESIZE_EVENT':
                    snow.resize(*size())
                    term.stream.write(term.clear)
                    shown = []
                    break
                if key.lower() == 'q' or key.name == 'KEY_ESCAPE':
                    return None
                if key == ' ':
                    paused = not paused
                if time.monotonic() >= due:
                    break
            if not paused:
                snow.settle()
                if snow.full:
                    if args.measure:
                        return snow.packing()
                    snow.sink()
                snow.fall()


def positive(text):
    value = float(text)
    if not 0 < value < float('inf'):
        raise argparse.ArgumentTypeError('must be a positive number')
    return value


def fraction(text):
    value = float(text)
    if not 0 <= value <= 1:
        raise argparse.ArgumentTypeError('must be between 0 and 1')
    return value


def pixels(text):
    width, separator, height = text.lower().partition('x')
    if not (separator and width.isdecimal() and height.isdecimal()
            and int(width) and int(height)):
        raise argparse.ArgumentTypeError('must look like 720x348')
    return int(width), int(height)


def color(text):
    try:
        ImageColor.getrgb(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None
    return text


def background(text):
    return text if text == 'transparent' else color(text)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, epilog='Keys: space pauses, q or Escape quits.')
    parser.add_argument('--speed', type=positive, default=20,
                        help='steps per second (default: %(default)s)')
    parser.add_argument('--density', type=positive, default=0.01,
                        help='new flakes per dot column per step (default: %(default)s)')
    parser.add_argument('--single', action='store_true',
                        help='drop one flake at a time, ignoring --density')
    motion = parser.add_mutually_exclusive_group()
    motion.add_argument('--drift', type=fraction, default=2 / 3,
                        help='chance of moving left or right instead of straight down: '
                             '0 is never, 1 is always (default: %(default).2f)')
    motion.add_argument('--gravity', type=fraction,
                        help='instead of --drift, let flakes wander in all eight directions '
                             'or stay put: 0 makes all nine equally likely, 1 is always '
                             'down, and values between blend the two')
    parser.add_argument('--seed', type=int, help='repeat a particular snowfall')
    parser.add_argument('--fill', type=fraction, default=0.75,
                        help='how much of the screen height the pile may reach before it '
                             'scrolls, or stops when measuring or saving '
                             '(default: %(default)s; 1 is the top)')
    parser.add_argument('--png', metavar='FILE',
                        help='skip the animation: grow a full pile and save it as an image')
    parser.add_argument('--size', type=pixels, default=(720, 348), metavar='WIDTHxHEIGHT',
                        help='image size for --png (default: 720x348, a Hercules screen)')
    parser.add_argument('--color', type=color, default='#ffb000',
                        help='snow color for --png (default: amber)')
    parser.add_argument('--background', type=background, default='black',
                        help="color behind the snow for --png, or 'transparent' "
                             '(default: %(default)s)')
    parser.add_argument('--measure', metavar='FILE',
                        help='when the pile is first about to scroll, append the fraction of '
                             "dots frozen in the screen's lower half to FILE and stop")
    args = parser.parse_args()

    if not args.png:
        term = Terminal()
        if not term.is_a_tty:
            parser.error('output must be a terminal')
    # Find out now, not after a long run, if a file cannot be written.
    for path in filter(None, (args.measure, args.png)):
        try:
            open(path, 'a').close()
        except OSError as error:
            parser.error(f'cannot write output: {error}')
    try:
        if args.png:
            snow = grow(args)
            save_png(snow, args.png, args.color, args.background)
            packing = snow.packing() if args.measure else None
        else:
            packing = run(term, args)
    except KeyboardInterrupt:
        return
    if packing is not None:
        with open(args.measure, 'a') as file:
            file.write(f'{packing}\n')


if __name__ == '__main__':
    main()
