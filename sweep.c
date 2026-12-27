/* Grow one pile of snow to the top of the screen and print its density.
 *
 *     sweep WIDTH HEIGHT SCORE SEED [single]
 *
 * Many flakes fall at once unless "single" is given.
 *
 * Prints the fraction of dots in the bottom half that hold snow, then the
 * number of steps. The rules are those of snow.py; check.py compares the two.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* New snowflakes per column per step, the default --density of snow.py. */
#define DENSITY 0.01

static uint64_t state;

/* SplitMix64, scaled to 0 <= result < 1. */
static double uniform(void)
{
    uint64_t z = state += 0x9E3779B97F4A7C15ull;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return ((z ^ (z >> 31)) >> 11) * 0x1p-53;
}

static void *need(void *memory)
{
    if (!memory) {
        fputs("out of memory\n", stderr);
        exit(1);
    }
    return memory;
}

typedef struct { int x, y; } Flake;     /* y counts up from the ground */

int main(int argc, char **argv)
{
    const int single = argc == 6 && !strcmp(argv[5], "single");
    if (argc != 5 && !single) {
        fprintf(stderr, "usage: %s WIDTH HEIGHT SCORE SEED [single]\n", argv[0]);
        return 2;
    }
    const int width = atoi(argv[1]), height = atoi(argv[2]);
    const double score = atof(argv[3]);
    state = strtoull(argv[4], NULL, 10);
    if (width < 1 || height < 2 || !(score >= 0 && score <= 1)) {
        fputs("need WIDTH >= 1, HEIGHT >= 2 and SCORE from 0 to 1\n", stderr);
        return 2;
    }

    /* One byte per dot, with an empty border so neighbors always exist. */
    const size_t stride = (size_t)width + 2;
    unsigned char *grid = need(calloc((size_t)height + 2, stride));
#define DOT(x, y) grid[((size_t)(y) + 1) * stride + (size_t)(x) + 1]

    Flake *flakes = NULL;
    size_t count = 0, capacity = 0;
    int top = 0;                        /* rows from the ground to the highest snow */
    unsigned long long steps = 0;

    for (;;) {
        /* Freeze every flake on the ground or touching snow, even at a corner. */
        size_t falling = 0;
        for (size_t i = 0; i < count; i++) {
            const Flake f = flakes[i];
            int touching = f.y == 0;
            for (int dy = -1; dy <= 1 && !touching && f.y <= top; dy++)
                for (int dx = -1; dx <= 1; dx++)
                    touching |= DOT(f.x + dx, f.y + dy);
            if (touching) {
                DOT(f.x, f.y) = 1;
                if (f.y >= top)
                    top = f.y + 1;
            } else {
                flakes[falling++] = f;
            }
        }
        count = falling;

        if (top == height)
            break;

        /* Move each flake down; with probability score, also left or right. */
        for (size_t i = 0; i < count; i++) {
            if (uniform() < score) {
                int sides[2], open = 0;
                if (flakes[i].x > 0)
                    sides[open++] = -1;
                if (flakes[i].x < width - 1)
                    sides[open++] = 1;
                const double pick = uniform();
                if (open)
                    flakes[i].x += sides[(int)(pick * open)];
            }
            flakes[i].y--;
        }

        int more = single ? count == 0 : (int)(width * DENSITY + uniform());
        for (; more > 0; more--) {
            if (count == capacity) {
                if (capacity > SIZE_MAX / 2 / sizeof *flakes)
                    need(NULL);
                capacity = capacity ? capacity * 2 : 1024;
                flakes = need(realloc(flakes, capacity * sizeof *flakes));
            }
            flakes[count++] = (Flake){ (int)(uniform() * width), height - 1 };
        }
        steps++;
    }

    size_t snow = 0;
    for (int y = 0; y < height / 2; y++)
        for (int x = 0; x < width; x++)
            snow += DOT(x, y);
    printf("%.17g %llu\n", (double)snow / ((double)(height / 2) * width), steps);
    return 0;
}
