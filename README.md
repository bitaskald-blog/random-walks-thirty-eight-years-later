# Random Walks, Thirty-Eight Years Later

*Bitaskáld, 2026-12-26. Originally published at [bitaskald.com](https://bitaskald.com/blog/posts/random-walks-thirty-eight-years-later/).*

It was in 1989, when I was 16, as I sat with my mother’s new Packard Bell XT clone in front of me and photocopies from the December 1988 issue of *Scientific American*. I still remember clearly [“Random walks that lead to fractal crowds.”](https://www.scientificamerican.com/article/computer-recreations-1988-12/) I loaded Turbo Pascal 4.0 from a floppy disk and smiled with glee, for I had a high resolution Hercules display, not text-only MDA and not the lower resolution CGA. Colors were nice, for games, but giving that up meant my resolution doubled from 640×200 monochrome pixels on a blurry color monitor to 720×348 monochrome on a crisp, sharp amber display. I wasn’t giving that up for colored text and cyan and magenta graphics.

The idea in the paper was simple: put a single point in the middle of the screen. Place another down, move it around in random directions until it bumps a fixed point and sticks, and repeat the process. I considered this, implemented a draft and found it frightfully slow. The chance of your randomly wandering point contacting the small number of fixed points you had in the beginning was low, low enough that generating an image took hours.

So I changed how my version worked. I’d pick a random point at the top of the screen, move it down one step randomly left, right or center until it’s at the bottom of the screen or adjacent to another point. Then leave it.

I now know mine is called [ballistic deposition](https://iopscience.iop.org/article/10.1088/0305-4470/18/2/005), a relative of [Diffusion Limited Aggregation](https://en.wikipedia.org/wiki/Diffusion-limited_aggregation). Only I didn’t know that when I wrote it in 1989 – my high school library carried *Scientific American*, not *Journal of Physics A: Mathematical and General*. I arrived at this independently.

I remember specifically how I designed my implementation. A Hercules display is 720 bit-sized pixels wide, so your memory location to bit twiddle is some function

    memory = x / 8 + y * 90

and I’m excluding the 4-way interleaving the Hercules display had. A multiply, read, test, set and write for every movement. Multiplication on this processor, an NEC V20, was about 4.3 times faster than the Intel 8088 it replaced, but still took dozens of cycles: [29 to 30](https://www.ceibo.com/eng/datasheets/NEC-V20-V30-Users-Manual.pdf#page=96), instead of the Intel’s [118 to 133](https://ardent-tool.com/CPU/docs/Intel/808x/manuals/210201-001.pdf#page=80).

But if you are curious, the actual code looked like this:

    memory = (x / 8) + (y / 4) * 90 + (y % 4) * 8192;
    mask = 0x80 >> (x % 8);

but a good programmer of the day would have written it as

    memory = (x >> 3) + (y >> 2) * 90 + ((y & 3) << 13);
    mask = 0x80 >> (x & 7);

Still no escaping the ×90 – sometimes you can expand constant multiples to shifts and adds, but there’s 4 shifts and 3 adds, and those operations aren’t so speedy as to beat a multiply.

I remember distinctly my optimization: I assigned to each pixel a single byte. A 720×348 display has 250,560 pixels. I had 640 KB. Four 64 KB segments. Simple. Minimal math: walk, reading each collection of bytes around your current position until you were adjacent to a non-zero byte, and write. Each time I wrote, I updated a pixel on the screen. It wasn’t the fastest and still took a few moments, but over a minute’s time or so (maybe, I don’t recall and lack this hardware to test its speed) the underlying pattern would appear. In exchange for about 40% of my computer’s RAM during runtime, I got sub-minute runtimes. Hey, it’s MS-DOS – not like there’s anything else running concurrently that’s using the RAM. Anyhow, it looked a lot like this:

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-tree.png" alt="Black dots on a plain background form a forest of thin, branching trees that rise from the bottom edge. The tallest branch reaches 70 percent of the way up the picture." /></p>
<figcaption>A 720×348 screen, filled 70% of the way up. Probabilities: down-left 1/3, straight down 1/3, down-right 1/3. <a href="https://bitaskald.com/blog/assets/snow/snow-growing.mp4">Watch this snowfall grow to the top of the screen</a> (19 seconds, 0.9 MB). Each frame adds 50 snowflakes.</figcaption>
</figure>

I tried a few variations. Each pixel has 8 directions it can go, so I tried different probabilities for different directions. The trees looked visibly different. I remember distinctly wanting to test, but running out of time. I had things to do, and in 1989 tasking your computer with work meant you didn’t get to use it at the same time. MS-DOS. Single tasking. Maybe I could have written a memory-efficient TSR, a program that stays in memory and works in the background, but I didn’t. I pushed it aside to be unanswered until I turned 53.

I revisited it once in my late 30s, writing an emulation in Python that used spheres and random angles, with a continuous distribution of some sort on the forward propagation angle. I froze each sphere when it came within range of another and showed it to a close friend. I remember calling it sewage, and she thought it was distressing that I’d disparage computer art.

So it’s December of 2026 and I remember my December 1988 question that I left unsolved for 38 years. What effect does the random distribution between its three forward angles have on packing density?

In these diagrams and plots the score is the probability that we’ll move down to the left or down to the right instead of just down. 1 means we always move left or right, and 0 means we always move down.

I tested that and found that, despite the images looking different, the overall packing density is very similar.

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-1.png" alt="A full screen of tangled, bushy branches with ragged gaps between them." /></p>
<figcaption><strong>Score 1.</strong> Probabilities: down-left 0.5, straight down 0, down-right 0.5.</figcaption>
</figure>

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-0.75.png" alt="A full screen of branches, still tangled, with many uneven gaps." /></p>
<figcaption><strong>Score 0.75.</strong> Probabilities: down-left 0.375, straight down 0.25, down-right 0.375.</figcaption>
</figure>

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-0.5.png" alt="A full screen of branches that are a little finer and more upright, with slanted gaps." /></p>
<figcaption><strong>Score 0.5.</strong> Probabilities: down-left 0.25, straight down 0.5, down-right 0.25.</figcaption>
</figure>

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-0.25.png" alt="A full screen of fine branches with long, slanted gaps between groups of trees." /></p>
<figcaption><strong>Score 0.25.</strong> Probabilities: down-left 0.125, straight down 0.75, down-right 0.125.</figcaption>
</figure>

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-0.png" alt="A full screen of very fine, even branches with long, straight, slanted gaps." /></p>
<figcaption><strong>Score 0.</strong> Probabilities: down-left 0, straight down 1, down-right 0.</figcaption>
</figure>

To measure this, we fill until the first snowflake reaches the top and then take the density of the bottom 50%: the pixels with snow divided by all of the pixels there. We measured at 0.05 intervals from 1 to 0, with 100 runs at each.

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-packing.svg" alt="Line chart of packing density for scores from 0 to 1. The line is almost flat, going from 25.9 percent at score 0 to 25.2 percent at score 1." /></p>
<figcaption>Each dot is the average of 100 runs. The thin lines go from the lowest run to the highest. <a href="https://bitaskald.com/blog/assets/snow/snow-packing.csv">Download all 2,100 results</a>.</figcaption>
</figure>

The average density was 25.9% at a score of 0 and 25.2% at a score of 1, a small steady decline.

My 1989 program dropped one point at a time. The program I used here drops many at a time, and they ignore each other until they land. Here are both, with a 1/3, 1/3, 1/3 probability.

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-one.png" alt="A full screen of branching trees, grown one snowflake at a time." /></p>
<figcaption><strong>One at a time.</strong> Probabilities: down-left 1/3, straight down 1/3, down-right 1/3. The density of this image is 25.3%.</figcaption>
</figure>

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-many.png" alt="A full screen of branching trees, grown with many snowflakes falling at once. It looks much like the one before." /></p>
<figcaption><strong>Many at a time.</strong> Probabilities: down-left 1/3, straight down 1/3, down-right 1/3. The density of this image is 25.4%.</figcaption>
</figure>

Over 1,000 runs of each, the average density was 25.1% for one at a time and 25.4% for many at a time. [Download all 2,000 results](https://bitaskald.com/blog/assets/snow/snow-one-or-many.csv).

The source code is in this repository. [REPRODUCING.md](REPRODUCING.md) explains how to run it.

This essay is licensed under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). The code is licensed under the [Apache License 2.0](LICENSE).
