//! Diffusion-limited aggregation, counting the steps each point takes.
//!
//! One point is fixed in the middle of the screen. Each new point starts at a
//! random empty dot and moves in one of the 8 directions, chosen at random each
//! step, until it touches a fixed point, even at a corner. Then it is fixed too.
//! A move that would leave the screen counts as a step but does nothing.
//! Prints the x, y and step count of each new point, y counting down.

use random_walks::{argument, fail, Random, Screen};
use std::io::{self, BufWriter, Write};

const USAGE: &str = "usage: wander WIDTH HEIGHT POINTS SEED";

const EMPTY: u8 = 0;
const FIXED: u8 = 1;
const TOUCHING: u8 = 2; // empty, but next to a fixed point
const EDGE: u8 = 3; // the border around the screen

fn main() -> io::Result<()> {
    let width: usize = argument(1, USAGE);
    let height: usize = argument(2, USAGE);
    let points: usize = argument(3, USAGE);
    let mut random = Random(argument(4, USAGE));
    if width.checked_mul(height).is_none_or(|size| points >= size) {
        fail("need a screen with room for the first point and POINTS more");
    }
    let mut screen = Screen::new(width, height).unwrap_or_else(|| fail("out of memory"));
    let ways = screen.ways();
    screen.dots.fill(EDGE);
    for y in 0..height {
        let start = screen.index(0, y);
        screen.dots[start..start + width].fill(EMPTY);
    }

    let mut output = BufWriter::new(io::stdout().lock());
    let mut here = screen.index(width / 2, height / 2);
    for point in 0.. {
        screen.dots[here] = FIXED;
        for way in ways {
            let neighbor = &mut screen.dots[here.wrapping_add_signed(way)];
            if *neighbor == EMPTY {
                *neighbor = TOUCHING;
            }
        }
        if point == points {
            break;
        }

        here = loop {
            let x = random.below(width);
            let y = random.below(height);
            let start = screen.index(x, y);
            if screen.dots[start] != FIXED {
                break start;
            }
        };
        let mut steps = 0u64;
        while screen.dots[here] != TOUCHING {
            let there = here.wrapping_add_signed(ways[(random.bits() >> 61) as usize]);
            if screen.dots[there] != EDGE {
                here = there;
            }
            steps += 1;
        }
        writeln!(
            output,
            "{} {} {steps}",
            here % screen.stride - 1,
            here / screen.stride - 1
        )?;
    }
    output.flush()
}
