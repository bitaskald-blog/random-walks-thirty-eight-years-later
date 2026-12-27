//! Grow one pile of snow to the top of the screen and print its density.
//!
//! Prints the fraction of dots in the bottom half that hold snow, then the
//! number of steps. Many flakes fall at once unless "single" is given. With
//! "gaps", a second line counts the horizontal gaps in the bottom half: runs of
//! empty dots with snow on both sides, of length 1, 2, 3 and so on. The
//! rules are those of snow.py; check.py compares the two.

use random_walks::{argument, fail, Random, Screen};

const USAGE: &str = "usage: sweep WIDTH HEIGHT SCORE SEED [single] [gaps]";

/// New snowflakes per column per step, the default --density of snow.py.
const DENSITY: f64 = 0.01;

fn main() {
    let width: usize = argument(1, USAGE);
    let height: usize = argument(2, USAGE);
    let score: f64 = argument(3, USAGE);
    let mut random = Random(argument(4, USAGE));
    let (mut single, mut gaps) = (false, false);
    for word in std::env::args().skip(5) {
        match word.as_str() {
            "single" => single = true,
            "gaps" => gaps = true,
            _ => fail(USAGE),
        }
    }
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

    if gaps {
        let mut counts = vec![0u64; width];
        for y in 0..half {
            let start = screen.index(0, y);
            let mut last = None;
            for (x, _) in (0..)
                .zip(&screen.dots[start..start + width])
                .filter(|(_, &dot)| dot != 0)
            {
                if let Some(last) = last.replace(x) {
                    let gap: usize = x - last - 1;
                    counts[gap] += 1;
                }
            }
        }
        // Neighboring dots of snow have no gap between them.
        let text: Vec<String> = counts[1..].iter().map(u64::to_string).collect();
        println!("{}", text.join(" "));
    }
}
