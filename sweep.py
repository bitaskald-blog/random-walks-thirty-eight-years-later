#!/usr/bin/env python3
"""Measure packing density for every score from 0 to 1 and write a CSV file."""
import argparse
import csv
import os
import statistics
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(directory):
    program = Path(directory) / 'sweep'
    subprocess.run([os.getenv('CC', 'cc'), '-O2', '-o', program, HERE / 'sweep.c'], check=True)
    return program


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', default='snow-packing.csv')
    parser.add_argument('--runs', type=int, default=100, help='runs per score (default: 100)')
    parser.add_argument('--width', type=int, default=720)
    parser.add_argument('--height', type=int, default=348)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error('--runs must be at least 1')

    scores = [i / 20 for i in range(21)]
    jobs = [(score, run) for score in scores for run in range(1, args.runs + 1)]
    with tempfile.TemporaryDirectory() as directory:
        program = build(directory)

        def measure(job):
            score, run = job
            output = subprocess.check_output(
                [program, str(args.width), str(args.height), repr(score), str(run)], text=True)
            return score, run, float(output.split()[0])

        with ThreadPoolExecutor(os.cpu_count()) as pool:
            rows = list(pool.map(measure, jobs))

    with open(args.output, 'w', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['score', 'run', 'density'])
        writer.writerows(rows)
    for score in scores:
        print(f'{score:.2f}  {statistics.mean(r[2] for r in rows if r[0] == score):.4f}')


if __name__ == '__main__':
    main()
