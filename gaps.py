#!/usr/bin/env python3
"""Count horizontal gaps in the bottom half of the screen for every score.

A gap is a run of empty dots with snow on both sides. Writes a CSV file with one
row per run: the score, the run, and how many gaps were 1 dot wide, 2 dots wide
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
    args = parser.parse_args()
    if args.runs < 1:
        parser.error('--runs must be at least 1')
    program = build('sweep')
    scores = [i / 20 for i in range(21)]

    def count(job):
        score, run = job
        output = subprocess.check_output(
            [program, '720', '348', repr(score), str(run), 'gaps'], text=True)
        return [int(number) for number in output.splitlines()[1].split()]

    jobs = [(score, run) for score in scores for run in range(1, args.runs + 1)]
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        counts = list(pool.map(count, jobs))

    widest = max(width for row in counts for width, gaps in enumerate(row, 1) if gaps)
    with open(args.output, 'w', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['score', 'run', *range(1, widest + 1)])
        writer.writerows([*job, *row[:widest]] for job, row in zip(jobs, counts))
    for score in scores:
        total = [sum(column) for column in
                 zip(*(row for job, row in zip(jobs, counts) if job[0] == score))]
        average = sum(width * gaps for width, gaps in enumerate(total, 1)) / sum(total)
        print(f'{score:.2f}  average gap {average:.3f}')


if __name__ == '__main__':
    main()
