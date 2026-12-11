# 0/1 Knapsack Blitz — Fastest Solver

[![bounty](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/ban10ultra-ui/knapsack-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/ban10ultra-ui/knapsack-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

An exact 0/1 knapsack solver in Python 3.13 (standard library only) for the
make.fun bounty "0/1 Knapsack Blitz: Fastest Solver Wins". It reads the batch
in `/input/<id>.in` and writes one exact optimum per case to
`/output/<id>.out`.

## How it works

Input is parsed in one pass (`map(int, data.split())`) and walked by index.
Items heavier than the capacity and items of value 0 are dropped while
reading. Each case then picks the cheapest exact method:

- **Everything fits** — if the usable items' total weight is at most `W`,
  the answer is their total value.
- **Meet in the middle** (`n ≤ 30`) — each half is reduced to its Pareto
  frontier (dominated subset sums pruned as they are built; when pruning
  stops paying, the rest is enumerated plainly and pruned once), then the
  frontiers are combined with binary search.
- **Dense DP** — over capacities (`dp[c]` = best value at exact weight `c`,
  stored offset by one so 0 marks unreachable) or over values
  (`dp[v]` = lightest weight reaching value `v`), chosen by estimated cell
  count `n·min(W, total weight)` vs `n·total value`. The inner update is a
  single list comprehension over zipped slices, truncated to the reachable
  width.
- **Pareto-frontier DP under a work budget** — when the frontier stays tiny
  against the DP's size (heaviest bundles first), it finishes far sooner
  than the dense DP; if it grows past a hundredth of the DP's cell count,
  the dense DP takes over.

Before the DP stage, exact reductions shrink the item set: for the capacity
side only the `⌊W/w⌋` most valuable items of each weight `w` survive (more
can never be taken); for the value side only the lightest items of each
value survive, capped where their combined weight would exceed `W`.
Identical items are merged by binary splitting into `O(log count)` bundles.

## Correctness

Verified against the kit's public examples (including the corrected second
example: 0 and 11), a brute-force enumerator on small cases, an independent
meet-in-the-middle reference, and an independent frontier reference across
all four bound regimes and edge cases (no items, `W = 0`, every item too
heavy, zero values, duplicates, exact fits, `W = 10^18`). Two runs on the
same input produce byte-identical output.

## License

MIT — see [LICENSE](LICENSE).
