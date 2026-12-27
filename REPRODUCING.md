# Reproducing the results

This is the code behind [the essay](README.md).

A snowflake starts at a random spot in the top row and falls one row at a time.
It stops when it reaches the bottom or touches snow that has already stopped.
The **score** is the probability that it moves down-left or down-right instead
of straight down. Left and right are equally likely. The question is whether the
score changes how tightly the snow packs.

## Running it

You need [uv](https://docs.astral.sh/uv/), which fetches the Python packages, and
[Rust](https://rustup.rs/) for the measurements.

Watch it fall in a terminal (space pauses, q quits):

    uv run snow.py --drift 0.5

Here `--drift` is the score. Remake the pictures:

    for score in 1 0.75 0.5 0.25 0; do
        uv run snow.py --png snow-$score.png --drift $score --fill 1 --seed 1989 \
            --color black --background transparent
    done
    uv run snow.py --png snow-tree.png --fill 0.7 --seed 1989 \
        --color black --background transparent

The one-at-a-time and many-at-a-time pictures use the default score of 2/3:

    uv run snow.py --png snow-one.png --single --fill 1 --seed 1989 \
        --color black --background transparent
    uv run snow.py --png snow-many.png --fill 1 --seed 1989 \
        --color black --background transparent

Remake the measurements and the videos (the videos also need ffmpeg):

    python3 sweep.py snow-packing.csv
    python3 sweep.py --compare --runs 1000 snow-one-or-many.csv
    python3 gaps.py snow-gaps.csv
    python3 gaps.py --compare --runs 1000 snow-one-or-many-gaps.csv
    uv run wander.py snow-wander-steps.csv --png snow-wander.png
    uv run video.py snow-growing.mp4
    uv run video.py wander snow-wander.mp4

## How it is measured

- The screen is 720 by 348 dots, the size of a Hercules display.
- Snow falls until some of it freezes in the top row. Then the run stops.
- Density is the number of dots with snow in the bottom half of the screen,
  divided by all the dots in the bottom half.
- There are 21 scores, 0 to 1 in steps of 0.05, with 100 runs of each.
- Many flakes fall at once, about one new flake per 100 columns per step.
  They ignore each other until they land. With `--single`, only one falls at a time.
- Touching at a corner counts as touching.
- A flake at the left or right edge that moves sideways always moves inward.
  Nothing wraps around from one edge to the other.

The Rust programs in `src/bin` do the measuring because they are much faster than
Python. Check that both agree exactly when given the same random numbers:

    uv run check.py

## Data

[snow-packing.csv](https://bitaskald.com/blog/assets/snow/snow-packing.csv) has one row per run: the score, the run number (which is
also the random seed), and the density from 0 to 1.

[snow-one-or-many.csv](https://bitaskald.com/blog/assets/snow/snow-one-or-many.csv) compares one flake
at a time (`single`) with many at once (`many`), 1,000 runs of each, at a score of 2/3 only.

[snow-gaps.csv](https://bitaskald.com/blog/assets/snow/snow-gaps.csv) has one row per run: the score, the run number,
and how many horizontal gaps in the bottom half were 1 dot wide, 2 dots wide and so on.
A gap has snow on both sides, so empty dots at the edge of the screen are not counted.
[snow-one-or-many-gaps.csv](https://bitaskald.com/blog/assets/snow/snow-one-or-many-gaps.csv) counts them for the
1,000 runs of each kind in snow-one-or-many.csv.

[snow-wander-steps.csv](https://bitaskald.com/blog/assets/snow/snow-wander-steps.csv) has one row per dust mote, in the order
they were placed: the average steps over 500 runs, the steps that 10% and 90% of the
runs stayed within, and the steps in the run that is drawn.

## The wandering points

`src/bin/wander.rs` follows the idea in the 1988 article. One point is fixed in the
middle of the screen. Each new point starts at a random empty dot and moves in one of
the 8 directions, each equally likely, until it touches a fixed point. A move that would
leave the screen counts as a step but does nothing. A point that starts next to a fixed
point takes 0 steps.

`snow.py` also has a `--gravity` mode that the essay does not use.

## License

Copyright 2026 Bitaskáld. The code is licensed under the [Apache License 2.0](LICENSE).
The essay in [README.md](README.md), with its pictures and videos, is licensed under
[Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
