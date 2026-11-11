"""Simulate power traces and screen challenge kernels for sequential recovery."""

import numpy as np

CANDIDATES = np.arange(-128, 128, dtype=np.int64)
MASK = (1 << 32) - 1
BYTE_HW = np.array([int(i).bit_count() for i in range(256)], dtype=np.uint8)


def hd(old, new):
    """HD of fixed-width two's-complement 32-bit register states."""
    z = (np.asarray(old, dtype=np.int64) & MASK) ^ (np.asarray(new, dtype=np.int64) & MASK)
    return sum(BYTE_HW[(z >> shift) & 255] for shift in (0, 8, 16, 24)).astype(float)


def hypotheses(x, prefix, index):
    old = x[:, :index].astype(np.int64) @ np.asarray(prefix, dtype=np.int64)
    return hd(old[:, None], old[:, None] + x[:, index, None] * CANDIDATES)


def correlations(h, y):
    h = h - h.mean(axis=0)
    y = y - y.mean()
    denom = np.sqrt((h * h).sum(axis=0) * (y * y).sum())
    # Constant predictions (including candidate 0) have undefined Pearson r.
    # They are excluded, not converted into a plausible score.
    return np.divide(h.T @ y, denom, out=np.full(h.shape[1], np.nan), where=denom > 0)


def simulate(x, weights, rng, sigma):
    old = np.zeros(len(x), dtype=np.int64)
    traces = np.full((len(x), 108), 20.0)
    pulse = np.array([0.15, 0.6, 1.0, 0.6, 0.15])
    for j, w in enumerate(weights):
        new = old + x[:, j] * int(w)
        leak = hd(old, new)
        center = 6 + 12 * j
        traces[:, center - 2:center + 3] += leak[:, None] * pulse
        old = new
    return traces + rng.normal(0, sigma, traces.shape)


def recover(x, traces, first_weight):
    prefix = [first_weight]
    # Positive gain is calibrated from the known first MAC. Prespecified
    # sample centers avoid selecting noise peaks across all time samples.
    for j in (1, 2, 3):
        scores = correlations(hypotheses(x, prefix, j), traces[:, 6 + 12 * j])
        if not np.isfinite(scores).any():
            return prefix
        ordered = np.argsort(np.nan_to_num(scores, nan=-np.inf))
        prefix.append(int(CANDIDATES[ordered[-1]]))
    return prefix
