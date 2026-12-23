"""A quick look at the two tests on made-up patients. Run: python -m samegrid.demo"""
import numpy as np

from samegrid.calibrate import one

REPEATS, SEED, PATIENTS = 30, 7, 8
CASES = (("nothing changed", 0.0), ("30% of cells moved to one type", 0.30))


def count_alarms(effect, repeats, seed):
    """How often the naive test and samegrid give p at or below 0.05."""
    seeds = np.random.SeedSequence(seed).spawn(repeats)
    p = [one(("demo", "cells", PATIENTS, effect, s))[1:] for s in seeds]
    return tuple(int(k) for k in (np.array(p) <= 0.05).sum(axis=0))


def main(repeats=REPEATS):
    print(f"Made-up cells, {PATIENTS} against {PATIENTS} patients, {repeats} repeats.")
    print(f"{'':32}{'naive test':>12}{'samegrid':>12}")
    for name, effect in CASES:
        naive, block = count_alarms(effect, repeats, SEED)
        print(f"{name:32}{f'{naive} of {repeats}':>12}{f'{block} of {repeats}':>12}")
    print("Counts are alarms. When nothing changed, about 1 in 20 is right.")
    print("With so few repeats the count varies. The table in the README uses up to 1000.")


if __name__ == "__main__":
    main()
