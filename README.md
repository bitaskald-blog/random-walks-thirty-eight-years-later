# Random Walks, Thirty-Eight Years Later

*Bitaskáld, 2026-12-26. Originally published at [bitaskald.com](https://bitaskald.com/blog/posts/random-walks-thirty-eight-years-later/).*

It was December 1988. I was 15, sitting in front of my mother’s new Packard Bell XT clone with photocopies from that month’s issue of *Scientific American*. I still remember clearly [“Random walks that lead to fractal crowds.”](https://www.scientificamerican.com/article/computer-recreations-1988-12/) I loaded Turbo Pascal 4.0 from a floppy disk and smiled with glee, for I had a high-resolution Hercules display, not text-only MDA and not the lower-resolution CGA. Colors were nice, for games, but giving that up meant my pixel count nearly doubled from 640×200 monochrome pixels on a blurry color monitor to 720×348 monochrome on a crisp, sharp amber display. I wasn’t giving that up for colored text and cyan and magenta graphics.

## The Original Experiment

The idea in the paper was simple: put a single point in the middle of the screen. Place another down, move it around in random directions until it bumps a fixed point and sticks, and repeat the process. I considered this, implemented a draft and found it frightfully slow. The chance of your randomly wandering point contacting the small number of fixed points you had in the beginning was low, low enough that generating an image would have taken hours.

To see how slow, I wrote it again. One point is fixed in the middle of the screen. Each dust mote starts at a random place and moves in one of 8 directions, picked at random each step, until it touches. If a move would take it off any of the four edges of the screen, it stays where it is and picks again, and that still counts as a step. I counted the steps for each of the first 10,000 dust motes.

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-wander.png" alt="Thin, crooked branches spread out in every direction from a point in the middle of the screen, with wide empty spaces between them." /></p>
<figcaption><a href="https://en.wikipedia.org/wiki/Diffusion-limited_aggregation">Diffusion-limited aggregation</a>: the first 10,000 dust motes on a 720×348 screen. Probabilities: 1/8 for each of the 8 directions. <a href="https://bitaskald.com/blog/assets/snow/snow-wander.mp4">Watch it grow</a> (20 seconds, 0.2 MB). Each frame adds 10 dust motes.</figcaption>
</figure>

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-wander-steps.svg" alt="Scatter plot of the steps each dust mote took, on a log scale, for dust motes 1 to 10,000. Single dust motes range from 0 to about 2 million steps. The average falls from about 327,000 steps for the first 100 dust motes to about 16,500 for the last 100." /></p>
<figcaption>Steps for each dust mote. The gray dots are the run in the picture. The line is the average of 500 runs, in groups of 100 dust motes. <a href="https://bitaskald.com/blog/assets/snow/snow-wander-steps.csv">Download the results</a>.</figcaption>
</figure>

The first 100 dust motes took about 327,000 steps each on average. The last 100 took about 16,500 each.

Only I never let it run long enough to find that out at the time. I now know my intuition was right: the first 10,000 dust motes require about 628 million steps. 628 million steps, each requiring a call to random, some arithmetic and several memory accesses, are not happening on an XT, not when other people need to use the machine at some point for homework. Including me. In MS-DOS you can’t run more than one task, so I couldn’t use my word processor while this ran. You just can’t leave something running in the background and come back the next day.

## Making It Fast in 1988

So I changed how my version worked. I’d pick a random point at the top of the screen, move it down one step randomly left, right or center until it’s at the bottom of the screen or adjacent to another point. Then leave it. The paper moved a point around randomly in two dimensions. Mine fell left-down, down or right-down.

I now know I’d independently arrived at [ballistic deposition](https://iopscience.iop.org/article/10.1088/0305-4470/18/2/005) and a family of variations on it. Only I didn’t know that when I wrote it in 1988 — my high school library carried *Scientific American*, not *Journal of Physics A: Mathematical and General*.

I remember specifically how I designed my implementation. A Hercules display is 720 bit-sized pixels wide, so your memory location to bit twiddle is some function

    memory := x div 8 + y * 90;

and I’m excluding the four-way interleaving the Hercules display had. A multiply to find the address, then reads and tests of the neighboring pixels, for every movement. The set and write happen only once, when the point lands. Unsigned 16-bit register multiplication on this processor, an NEC V20, was about 4.3 times faster than on the Intel 8088 it replaced, but still took dozens of cycles: [29 to 30](https://www.ceibo.com/eng/datasheets/NEC-V20-V30-Users-Manual.pdf#page=96), instead of the Intel’s [118 to 133](https://ardent-tool.com/CPU/docs/Intel/808x/manuals/210201-001.pdf#page=80).

But if you are curious, the actual code looked like this:

    memory := (x div 8) + (y div 4) * 90 + (y mod 4) * 8192;
    mask := $80 shr (x mod 8);

but a good programmer of the day would have written it as

    memory := (x shr 3) + (y shr 2) * 90 + ((y and 3) shl 13);
    mask := $80 shr (x and 7);

Then there’s the ×90 — sometimes you can expand constant multiples into shifts and adds, but on this particular processor it wasn’t obvious that doing so would be any faster than multiplying. You could look it up instead, in a table with 348 entries, one for each row, but if the lookup is too expensive, there’s another inexpensive solution for this hardware — my points were descending vertically on the framebuffer, so I could keep four different offsets, one for each of the four interleaved banks, and take turns using them. Each new downward step only requires adding 90 bytes to one of them, much more efficient than multiplying by 90 each time. I gave up on both because I’d still be doing constant reads against video RAM, with, as I recall, 2 to 6 wait states (cycles the processor spends waiting) and IOCHRDY negotiation (the card telling the processor when it’s ready), instead of zero-wait-state main RAM. I can’t find references backing that today. Burning 256 KB of RAM meant I didn’t have to bit twiddle to find which pixel was set. I could use the entire byte in a branch. Besides, my earlier experiences programming a TI-99/4A made me allergic to storing program state in slow video RAM, but we’ll talk about that in my next blog post.

I remember distinctly my optimization: I assigned to each pixel a single byte. A 720×348 display has 250,560 pixels. I had 640 KB. Four 64 KB segments would hold the entire display at one byte per pixel. Simple. Minimal math: walk, reading each collection of bytes around your current position until you were adjacent to a non-zero byte, and write. Each time I wrote, I updated a pixel on the screen. It wasn’t as fast as I hoped for, but the pixels appeared quickly enough — I just don’t recall the run time and lack this hardware to test its speed. In exchange for 40% of my computer’s RAM during runtime, I got substantially faster runtimes. Hey, it’s MS-DOS — not like there’s anything else running concurrently that’s using the RAM. Anyhow, it looked a lot like this:

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-tree.png" alt="Black dots on a plain background form a forest of thin, branching trees that rise from the bottom edge. The tallest branch reaches 70 percent of the way up the picture." /></p>
<figcaption>A 720×348 screen, filled 70% of the way up. Probabilities: down-left 1/3, straight down 1/3, down-right 1/3. <a href="https://bitaskald.com/blog/assets/snow/snow-growing.mp4">Watch this snowfall grow to the top of the screen</a> (19 seconds, 0.9 MB). Each frame adds 50 snowflakes.</figcaption>
</figure>

I tried a few variations. Each pixel has eight directions it can go, so I tried different probabilities for different directions. The trees looked visibly different. I remember distinctly wanting to test, but running out of time. I had things to do, and in 1988 tasking your computer with work meant you didn’t get to use it at the same time. It’s still an MS-DOS machine. Still single tasking. Maybe I could have written a memory-efficient TSR, a program that stays in memory and works in the background, but I didn’t. I pushed it aside to be unanswered until I turned 53.

I revisited it once in my late 30s, writing an emulation in Python that used spheres and random angles, with a continuous distribution of some sort on the forward propagation angle. I froze each sphere when it came within range of another and showed it to a close friend. I remember calling it sewage, and she thought it was distressing that I’d disparage computer art.

## Thirty-Eight Years Later

So it’s December of 2026 and I remember my December 1988 question that I left unsolved for 38 years. What effect does the random distribution between the three forward angles have on packing density?

In these diagrams and plots the score is the probability that we’ll move down to the left or down to the right instead of just down. A score of 1 means we always move down-left or down-right, with equal probability. A score of 0 means we always move straight down. At 0, we have ballistic deposition in its next-nearest-neighbor form, where touching at a corner counts.

The left and right edges of the screen act like walls. If a snowflake at an edge would move off the screen, it moves down and inward instead. It never comes back in on the other side. That’s how the program I used here works. I don’t remember how I handled edges in 1988.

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

To measure the packing density, we fill until the first snowflake reaches the top and then take the density of the bottom 50%: the pixels with snow divided by all of the pixels there. We measured at 0.05 intervals from 1 to 0, with 100 runs at each.

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-packing.svg" alt="Line chart of packing density for scores from 0 to 1. The line is almost flat, going from 25.85 percent at score 0 to 25.25 percent at score 1." /></p>
<figcaption>Each dot is the average of 100 runs. The thin lines go from the lowest run to the highest. <a href="https://bitaskald.com/blog/assets/snow/snow-packing.csv">Download all 2,100 results</a>.</figcaption>
</figure>

The average density was 25.85% at a score of 0 and 25.25% at a score of 1, a small steady decline.

## Measuring the Empty Space

But the images look different. I’m not satisfied saying something looks different; I want to know how to characterize if it’s different.

So I measured the empty space. Go across each row of pixels in the lower 50% of the screen and you’ll find gaps: runs of empty pixels with snow on both sides. Empty pixels between the snow and the left or right edge of the screen don’t count, and a gap never wraps around from one edge to the other. Some are 1 pixel long, some are 2, some are 10 or more. A histogram counts how many there are of each length. I made one for each score and compared them.

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-gaps.svg" alt="Line chart of the share of gaps by length for scores 0, 0.25, 0.5, 0.75 and 1. Gaps 1 pixel long fall from 29.9 percent of all gaps at score 0 to 19.7 percent at score 1. The lines cross near 4 pixels, and longer gaps are more common at higher scores." /></p>
<figcaption>How long the gaps are, for five scores. Each line combines 100 runs.</figcaption>
</figure>

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-gaps-log.svg" alt="The same data on a log scale, for gaps up to 26 pixels. Past about 10 pixels each line is nearly straight, and it falls more slowly at higher scores." /></p>
<figcaption>The same gaps on a log scale, which shows the long ones.</figcaption>
</figure>

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-gaps-average.svg" alt="Line chart of the average gap length. It rises steadily from 2.88 pixels at score 0 to 3.95 pixels at score 1." /></p>
<figcaption>The average gap. The band goes from the lowest of 100 runs to the highest. <a href="https://bitaskald.com/blog/assets/snow/snow-gaps.csv">Download the results</a>.</figcaption>
</figure>

The histograms are different. At a score of 0, 29.9% of the gaps are just 1 pixel long. At a score of 1, only 19.7% are. The long gaps go the other way: gaps of 10 or more pixels go from 1.2% of all the gaps to 5.9%.

The average gap grows steadily with the score, from 2.88 pixels to 3.95. That’s 37% longer, while the density only dropped by about 2.3%, or 0.6 percentage points. There’s almost the same amount of snow, but the more it moves left or right, the longer the gaps in it are.

## One Snowflake at a Time

My 1988 program dropped one point at a time. The program I used here drops many at a time, and they ignore each other until they land. Here are both, with a 1/3, 1/3, 1/3 probability. That’s a score of 2/3.

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-one.png" alt="A full screen of branching trees, grown one snowflake at a time." /></p>
<figcaption><strong>One at a time.</strong> Probabilities: down-left 1/3, straight down 1/3, down-right 1/3. The density of this image is 25.3%.</figcaption>
</figure>

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-many.png" alt="A full screen of branching trees, grown with many snowflakes falling at once. It looks much like the one before." /></p>
<figcaption><strong>Many at a time.</strong> Probabilities: down-left 1/3, straight down 1/3, down-right 1/3. The density of this image is 25.4%.</figcaption>
</figure>

Over 1,000 runs of each, the average density was 25.1% for one at a time and 25.4% for many at a time. [Download all 2,000 results](https://bitaskald.com/blog/assets/snow/snow-one-or-many.csv).

I compared the histograms of their gaps too, using the same 1,000 runs of each.

<figure>
<p><img src="https://bitaskald.com/blog/assets/snow/white/snow-one-or-many-gaps.svg" alt="Bar chart of the share of gaps by length, with one bar for one at a time and one for many at a time at each length from 1 to 12 pixels. The two bars are almost the same height at every length, starting at 23.4 and 23.7 percent for gaps 1 pixel long." /></p>
<figcaption>How long the gaps are when the snowflakes fall one at a time and many at a time. <a href="https://bitaskald.com/blog/assets/snow/snow-one-or-many-gaps.csv">Download the results</a>.</figcaption>
</figure>

They’re almost the same. The average gap was 3.635 pixels for one at a time and 3.604 pixels for many at a time. That’s a difference of less than 1%, compared to 37% between a score of 0 and a score of 1. I only compared them at a score of 2/3. All of the measurements from 0 to 1 dropped many at a time, so this doesn’t show that the two agree at every score.

So I’ve finally answered my 38-year-old question. Does the direction distribution matter?

If you’re measuring how much snow there is, a little bit.

If you’re measuring the spaces between the snowflakes, quite a lot.

The source code is in this repository. [REPRODUCING.md](REPRODUCING.md) explains how to run it.

This essay is licensed under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). The code is licensed under the [Apache License 2.0](LICENSE).
