# Regression results (same cases before and after)

| case | 1.0.0 | 1.1.0 | 1.1.1 (planted) |
|---|---|---|---|
| T01 | pass | pass | pass |
| T02 | pass | pass | pass |
| T03 | pass | pass | pass |
| T04 | pass | pass | pass |
| T05 | FAIL | pass | pass |
| N01 | pass | pass | pass |
| N02 | pass | pass | pass |
| N03 | pass | pass | pass |
| N04 | pass | pass | pass |
| N05 | pass | pass | pass |
| N06 | pass | pass | pass |
| N07 | pass | pass | pass |
| N08 | pass | pass | pass |
| O01 | pass | pass | FAIL |
| O02 | FAIL | pass | pass |
| O03 | pass | pass | FAIL |
| O04 | pass | pass | pass |
| O05 | pass | pass | pass |
| O06 | pass | pass | pass |
| O07 | pass | pass | pass |
| O08 | pass | pass | pass |
| O09 | pass | pass | FAIL |

Gate 1.0.0 -> 1.1.0: PASSED - ['no regression; version and changelog OK']
Gate 1.1.0 -> 1.1.1: BLOCKED - ["regressed cases: ['O01', 'O03', 'O09']"]
