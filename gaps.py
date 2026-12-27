#!/usr/bin/env python3
"""Count horizontal gaps in the bottom half of the screen for every score.

A gap is a run of empty dots with snow on both sides. Writes a CSV file with one
row per run: the score (or, with --compare, how the flakes fell), the run, and how many gaps were 1 dot wide, 2 dots wide
and so on.
"""
import argparse
import csv
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

from sweep import build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', default='snow-gaps.csv')
    parser.add_argument('--runs', type=int, default=100, help='runs per score (default: 100)')
    parser.add_argument('--compare', action='store_true',
                        help='instead compare dropping one flake at a time with many at once')
    args = parser.parse_args()
    if args.runs < 1:
        parser.error('--runs must be at least 1')
    program = build('sweep')
    if args.compare:
        # Equal chances of down-left, down and down-right, dropped both ways.
        name, cases = 'flakes', {'single': (2 / 3, ['single']), 'many': (2 / 3, [])}
    else:
        name, cases = 'score', {i / 20: (i / 20, []) for i in range(21)}

    def count(job):
        case, run = job
        score, extra = cases[case]
        output = subprocess.check_output(
            [program, '720', '348', repr(score), str(run), *extra, 'gaps'], text=True)
        return [int(number) for number in output.splitlines()[1].split()]

    jobs = [(case, run) for case in cases for run in range(1, args.runs + 1)]
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        counts = list(pool.map(count, jobs))

    widest = max(width for row in counts for width, gaps in enumerate(row, 1) if gaps)
    with open(args.output, 'w', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow([name, 'run', *range(1, widest + 1)])
        writer.writerows([*job, *row[:widest]] for job, row in zip(jobs, counts))
    for case in cases:
        total = [sum(column) for column in
                 zip(*(row for job, row in zip(jobs, counts) if job[0] == case))]
        average = sum(width * gaps for width, gaps in enumerate(total, 1)) / sum(total)
        print(f'{case}  average gap {average:.3f}')


if __name__ == '__main__':
    main()
