# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow"]
# ///
"""Count the steps each point takes in diffusion-limited aggregation.

Runs src/bin/wander.rs many times. Writes a CSV file with one row per point: the average
steps over all runs, the steps that 10% and 90% of the runs stayed within, and
the steps in the run that is drawn. Optionally draws that run.
"""
import argparse
import csv
import os
import statistics
import subprocess
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

from sweep import build

WIDTH, HEIGHT = 720, 348
DRAWN = 1989


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', default='wander-steps.csv')
    parser.add_argument('--points', type=int, default=10000)
    parser.add_argument('--runs', type=int, default=500)
    parser.add_argument('--png', help='draw the run with seed 1989, black on transparent')
    parser.add_argument('--white', action='store_true', help='use a white background')
    args = parser.parse_args()
    if args.runs < 2 or args.points < 1:
        parser.error('need at least 2 runs and 1 point')

    program = build('wander')

    def run(seed):
        output = subprocess.check_output(
            [program, str(WIDTH), str(HEIGHT), str(args.points), str(seed)], text=True)
        return [tuple(map(int, line.split())) for line in output.splitlines()]

    drawn = run(DRAWN)
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        runs = list(pool.map(lambda seed: [row[2] for row in run(seed)],
                             range(1, args.runs + 1)))

    with open(args.output, 'w', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['point', 'average', 'p10', 'p90', 'drawn'])
        for point, steps in enumerate(zip(*runs), 1):
            tenths = statistics.quantiles(steps, n=10, method='inclusive')
            writer.writerow([point, round(statistics.fmean(steps), 1), round(tenths[0]),
                             round(tenths[-1]), drawn[point - 1][2]])

    if args.png:
        image = Image.new('P', (WIDTH, HEIGHT))
        image.putpalette([255, 255, 255, 0, 0, 0])
        for x, y in [(WIDTH // 2, HEIGHT // 2), *((x, y) for x, y, _ in drawn)]:
            image.putpixel((x, y), 1)
        options = {} if args.white else {'transparency': 0}
        image.save(args.png, bits=1, optimize=True, **options)

    totals = [sum(steps) for steps in runs]
    print(f'steps per run: average {statistics.fmean(totals):.0f}, '
          f'lowest {min(totals)}, highest {max(totals)}; drawn {sum(r[2] for r in drawn)}')


if __name__ == '__main__':
    main()
