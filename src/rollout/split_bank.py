"""Accuracy intervals [0,.25), [.25,.5), [.5,.75), [.75,1]."""

from src.utils.io import check

LABELS = ("[0,25)", "[25,50)", "[50,75)", "[75,100]")


def bank(hits, n=32):
    check(n > 0 and 0 <= hits <= n, (hits, n))
    return min(4, 1 + hits * 4 // n)


def group(hits, n=32):
    return LABELS[bank(hits, n) - 1]
