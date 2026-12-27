//! Grow one pile of snow to the top of the screen and print its density.
//!
//! Prints the fraction of dots in the bottom half that hold snow, then the
//! number of steps. Many flakes fall at once unless "single" is given. The
//! rules are those of snow.py; check.py compares the two.

use random_walks::{argument, fail, Random, Screen};

const USAGE: &str = "usage: sweep WIDTH HEIGHT SCORE SEED [single]";

/// New snowflakes per column per step, the default --density of snow.py.
const DENSITY: f64 = 0.01;

fn main() {
    let width: usize = argument(1, USAGE);
    let height: usize = argument(2, USAGE);
    let score: f64 = argument(3, USAGE);
    let mut random = Random(argument(4, USAGE));
    let single = match std::env::args().nth(5).as_deref() {
        None => false,
        Some("single") => true,
        Some(_) => fail(USAGE),
    };
    if width < 1 || height < 2 || !(0.0..=1.0).contains(&score) {
        fail("need WIDTH >= 1, HEIGHT >= 2 and SCORE from 0 to 1");
    }
    let mut screen = Screen::new(width, height).unwrap_or_else(|| fail("out of memory"));
    let ways = screen.ways();

    let mut flakes: Vec<(usize, usize)> = Vec::new(); // y counts up from the ground
    let mut top = 0; // rows from the ground to the highest snow
    let mut steps = 0u64;

    loop {
        // Freeze every flake on the ground or touching snow, even at a corner.
        flakes.retain(|&(x, y)| {
            let here = screen.index(x, y);
            let touching = y == 0
                || y <= top
                    && ways
                        .iter()
                        .any(|&way| screen.dots[here.wrapping_add_signed(way)] != 0);
            if touching {
                screen.dots[here] = 1;
                top = top.max(y + 1);
            }
            !touching
        });

        if top == height {
            break;
        }

        // Move each flake down; with probability `score`, also left or right.
        for (x, y) in &mut flakes {
            if random.fraction() < score {
                let left = random.fraction() < 0.5;
                // At an edge, only one side is open.
                if *x > 0 && (left || *x == width - 1) {
                    *x -= 1;
                } else if *x < width - 1 {
                    *x += 1;
                }
            }
            *y -= 1;
        }

        let more = if single {
            usize::from(flakes.is_empty())
        } else {
            (width as f64 * DENSITY + random.fraction()) as usize
        };
        for _ in 0..more {
            flakes.push((random.below(width), height - 1));
        }
        steps += 1;
    }

    let half = height / 2;
    let snow: usize = (0..half)
        .map(|y| {
            let start = screen.index(0, y);
            screen.dots[start..start + width]
                .iter()
                .filter(|&&dot| dot != 0)
                .count()
        })
        .sum();
    println!("{} {steps}", snow as f64 / (half as f64 * width as f64));
}
