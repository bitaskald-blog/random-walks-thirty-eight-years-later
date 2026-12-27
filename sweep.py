#!/usr/bin/env python3
"""Measure packing density for every score from 0 to 1 and write a CSV file."""
import argparse
import csv
import os
import statistics
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(name):
    """Compile the Rust programs and return the path of one of them."""
    target = HERE / 'target'
    subprocess.run(['cargo', 'build', '--release', '--quiet', '--target-dir', target,
                    '--manifest-path', HERE / 'Cargo.toml'], check=True)
    return target / 'release' / name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', default='snow-packing.csv')
    parser.add_argument('--runs', type=int, default=100, help='runs per score (default: 100)')
    parser.add_argument('--compare', action='store_true',
                        help='instead compare dropping one flake at a time with many at once')
    parser.add_argument('--width', type=int, default=720)
    parser.add_argument('--height', type=int, default=348)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error('--runs must be at least 1')

    if args.compare:
        # Equal chances of down-left, down and down-right, dropped both ways.
        name, cases = 'flakes', {'single': (2 / 3, ['single']), 'many': (2 / 3, [])}
    else:
        name, cases = 'score', {i / 20: (i / 20, []) for i in range(21)}
    jobs = [(case, run) for case in cases for run in range(1, args.runs + 1)]
    program = build('sweep')

    def measure(job):
        case, run = job
        score, extra = cases[case]
        output = subprocess.check_output(
            [program, str(args.width), str(args.height), repr(score), str(run), *extra],
            text=True)
        return case, run, float(output.split()[0])

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        rows = list(pool.map(measure, jobs))

    with open(args.output, 'w', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow([name, 'run', 'density'])
        writer.writerows(rows)
    for case in cases:
        print(f'{case}  {statistics.mean(r[2] for r in rows if r[0] == case):.4f}')


if __name__ == '__main__':
    main()
