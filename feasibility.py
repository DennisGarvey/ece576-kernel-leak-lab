"""Instructor feasibility check for the proposed simulated-power lab.

Run: python3 feasibility.py
Requires NumPy. Synthetic data only; this is not a trained CNN or chip model.
The exported JSON contains answers and belongs in instructor materials.
"""
import json
from pathlib import Path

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
    evidence = []
    # Positive gain is calibrated from the known first MAC. Prespecified
    # sample centers avoid selecting noise peaks across all time samples.
    for j in (1, 2, 3):
        scores = correlations(hypotheses(x, prefix, j), traces[:, 6 + 12 * j])
        if not np.isfinite(scores).any():
            evidence.append({"index": j, "status": "inconclusive: no varying hypothesis"})
            return prefix, evidence
        order = np.argsort(np.nan_to_num(scores, nan=-np.inf))[::-1]
        best, second = order[:2]
        evidence.append({"index": j, "guess": int(CANDIDATES[best]),
                         "r": float(scores[best]), "runner_up": int(CANDIDATES[second]),
                         "gap": float(scores[best] - scores[second])})
        prefix.append(int(CANDIDATES[best]))
    return prefix, evidence


def main():
    # Deliberately varied signs and odd values; not asserted to be trained.
    weights = np.array([37, -53, 91, -29, 18, -7, 44, 12, -61], dtype=np.int64)
    rng = np.random.default_rng(576)
    x = rng.integers(-128, 128, size=(256, 9), dtype=np.int64)
    traces = simulate(x, weights, rng, sigma=2.0)
    recovered, evidence = recover(x, traces, int(weights[0]))
    assert recovered == weights[:4].tolist(), (recovered, evidence)

    # Independent reference for sign handling and fixed-width arithmetic.
    for a, b in [(0, -1), (-1, 0), (-27, 516), (123, -456), (0, 0)]:
        assert hd(a, b) == ((a & MASK) ^ (b & MASK)).bit_count()
    # A reset-to-zero toy model cannot distinguish these positive weights.
    x_all = np.arange(0, 128, dtype=np.int64)
    assert np.array_equal(hd(0, x_all * 1), hd(0, x_all * 2))
    # Identical input rows give zero-variance hypotheses: not a solvable CPA set.
    repeated = np.repeat(x[:1], 32, axis=0)
    assert np.isnan(correlations(hypotheses(repeated, [37], 1), np.arange(32))).all()

    # Check noiseless affine ambiguity for the actual required targets.
    ambiguity = []
    for j in (1, 2, 3):
        h = hypotheses(x, weights[:j], j)
        score = correlations(h, h[:, int(weights[j]) + 128])
        aliases = CANDIDATES[np.isclose(np.abs(score), 1, atol=1e-10, rtol=0)]
        assert aliases.tolist() == [int(weights[j])], (j, aliases)
        ambiguity.append({"index": j, "perfect_abs_correlation_candidates": aliases.tolist()})

    # Classroom tuning evidence: independent synthetic acquisition seeds,
    # same fixed kernel, sequential recovery (errors can propagate).
    trials = []
    for n, sigma in [(32, 2.0), (64, 2.0), (128, 2.0), (256, 2.0),
                     (32, 5.0), (64, 5.0), (128, 5.0), (256, 5.0)]:
        successes = 0
        for seed in range(40):
            gen = np.random.default_rng(1000 + seed)
            inputs = gen.integers(-128, 128, size=(n, 9), dtype=np.int64)
            t = simulate(inputs, weights, gen, sigma)
            guess, _ = recover(inputs, t, 37)
            successes += guess == weights[:4].tolist()
        trials.append({"traces": n, "noise_sigma_arbitrary_units": sigma,
                       "full_three_weight_successes": successes, "trials": 40})
    # A fresh dataset validates the selected prefix without selecting new guesses.
    validation_rng = np.random.default_rng(8576)
    validation_x = validation_rng.integers(-128, 128, size=(64, 9), dtype=np.int64)
    validation_t = simulate(validation_x, weights, validation_rng, sigma=2.0)
    validation = []
    for j in (1, 2, 3):
        scores = correlations(hypotheses(validation_x, recovered[:j], j), validation_t[:, 6 + 12*j])
        chosen = recovered[j] + 128
        validation.append({"index": j, "chosen_weight": recovered[j],
                           "held_out_r": float(scores[chosen]),
                           "held_out_rank": int(1 + np.sum(scores > scores[chosen]))})
    result = {"scope": "Synthetic sequential MAC; fixed illustrative kernel; not measured hardware",
              "seed": 576, "trace_count": 256, "noise_sigma_arbitrary_units": 2.0,
              "weights": weights.tolist(), "recovered_prefix": recovered,
              "evidence": evidence, "ambiguity_checks": ambiguity,
              "reset_zero_alias_example": [1, 2], "held_out_validation": validation,
              "sweep": trials}
    Path("feasibility-results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
