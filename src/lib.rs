//! What the simulations share: random numbers and a screen with a border.

/// The SplitMix64 random number generator.
pub struct Random(pub u64);

impl Random {
    pub fn bits(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// A number from 0 up to, but not including, 1.
    pub fn fraction(&mut self) -> f64 {
        (self.bits() >> 11) as f64 / (1u64 << 53) as f64
    }

    /// A whole number from 0 up to, but not including, `limit`.
    pub fn below(&mut self, limit: usize) -> usize {
        (self.fraction() * limit as f64) as usize
    }
}

/// One byte per dot, like the 1988 program. A border of empty dots means that
/// every dot on the screen has 8 neighbors. Dots are found by their index.
pub struct Screen {
    pub dots: Vec<u8>,
    pub stride: usize,
}

impl Screen {
    pub fn new(width: usize, height: usize) -> Option<Self> {
        let stride = width.checked_add(2)?;
        let size = height.checked_add(2)?.checked_mul(stride)?;
        // Offsets between dots are signed.
        isize::try_from(size).ok()?;
        let mut dots = Vec::new();
        dots.try_reserve_exact(size).ok()?;
        dots.resize(size, 0);
        Some(Self { dots, stride })
    }

    pub fn index(&self, x: usize, y: usize) -> usize {
        (y + 1) * self.stride + x + 1
    }

    /// The distance to each neighbor, row by row.
    pub fn ways(&self) -> [isize; 8] {
        let row = self.stride as isize;
        [-row - 1, -row, -row + 1, -1, 1, row - 1, row, row + 1]
    }
}

/// Read argument `position`, or say how to run the program and stop.
pub fn argument<T: std::str::FromStr>(position: usize, usage: &str) -> T {
    std::env::args()
        .nth(position)
        .and_then(|text| text.parse().ok())
        .unwrap_or_else(|| fail(usage))
}

pub fn fail(message: &str) -> ! {
    eprintln!("{message}");
    std::process::exit(2)
}
