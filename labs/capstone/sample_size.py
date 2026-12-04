"""How many held-out images do we need before ">95% accuracy" means something?

Pure Python (no numpy). Prints the tables used in accuracy_validation_rules.md:

    python labs/capstone/sample_size.py

Functions
  wilson_interval(k, n)              95% Wilson score interval for k successes out of n
  wilson_lower(p, n)                 lower bound when the observed rate is exactly p
  min_n_for_lower_bound(p, target)   smallest n whose Wilson lower bound is above `target`, observed rate p
  zero_failure_n(max_rate, conf)     smallest n with ZERO failures that shows the failure rate is below max_rate
  rule_of_three(n)                   approximate 95% upper bound on a failure rate after n trials with zero failures
"""
from __future__ import annotations

import math

Z95 = 1.959963984540054   # two-sided 95%


def wilson_interval(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    if n <= 0:
        raise ValueError("n must be positive")
    if not 0 <= k <= n:
        raise ValueError("k must be in 0..n")
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    lo = 0.0 if k == 0 else max(0.0, centre - half)
    hi = 1.0 if k == n else min(1.0, centre + half)      # exact at the edges (avoid 0.9999999)
    return lo, hi


def wilson_lower(p: float, n: int, z: float = Z95) -> float:
    """Wilson lower bound for an observed rate p over n samples (p need not be k/n exactly)."""
    if n <= 0:
        raise ValueError("n must be positive")
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half)


def min_n_for_lower_bound(p: float, target: float = 0.95, z: float = Z95, n_max: int = 10_000_000) -> int:
    """Smallest n such that wilson_lower(p, n) > target. Requires p > target."""
    if p <= target:
        raise ValueError("observed rate must be above the target, otherwise no sample size is enough")
    lo, hi = 1, 1
    while wilson_lower(p, hi, z) <= target:
        hi *= 2
        if hi > n_max:
            raise ValueError("n_max exceeded")
    while lo < hi:                       # the lower bound grows with n for fixed p: binary search
        mid = (lo + hi) // 2
        if wilson_lower(p, mid, z) > target:
            hi = mid
        else:
            lo = mid + 1
    return lo


def zero_failure_n(max_rate: float, confidence: float = 0.95) -> int:
    """Smallest n such that n trials with zero failures show failure rate < max_rate at `confidence` (exact binomial)."""
    if not 0 < max_rate < 1 or not 0 < confidence < 1:
        raise ValueError("max_rate and confidence must be in (0, 1)")
    return math.ceil(math.log(1 - confidence) / math.log(1 - max_rate))


def rule_of_three(n: int) -> float:
    return 3.0 / n


def main() -> None:
    print("Table 1 - Wilson 95% lower bound for an observed accuracy p on n held-out images")
    ns = [50, 100, 200, 500, 1000, 2000, 5000]
    print("| observed p | " + " | ".join(f"n = {n}" for n in ns) + " |")
    print("|---|" + "---|" * len(ns))
    for p in (0.95, 0.96, 0.97, 0.98, 0.99):
        print(f"| {p:.2f} | " + " | ".join(f"{wilson_lower(p, n):.3f}" for n in ns) + " |")
    print()
    print("Table 2 - smallest n so that the Wilson 95% lower bound is above 0.95")
    print("| observed p | smallest n | errors allowed at that n (about) |")
    print("|---|---|---|")
    for p in (0.96, 0.97, 0.98, 0.99):
        n = min_n_for_lower_bound(p, 0.95)
        print(f"| {p:.2f} | {n} | {math.floor(n * (1 - p) + 1e-9)} |")
    print()
    print("Table 3 - zero-failure rule: images (or defects) needed with NO error to show the error rate is below a limit")
    print("| error-rate limit | n with zero errors (exact, 95%) | rule of three (3/limit) |")
    print("|---|---|---|")
    for r in (0.05, 0.02, 0.01, 0.005):
        print(f"| {r:.3f} | {zero_failure_n(r)} | {math.ceil(3 / r)} |")


if __name__ == "__main__":
    main()
