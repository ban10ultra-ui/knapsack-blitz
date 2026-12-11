"""Exact 0/1 knapsack solver for the make.fun "Knapsack Blitz" bounty.

Reads the single batch file /input/<id>.in, writes one exact optimum per
case to /output/<id>.out.  Per case, after dropping items heavier than W
and items of value 0:

  * every usable item fits  -> answer is the total value
  * n <= 30 and cheapest    -> meet in the middle, both halves reduced to
                               their Pareto frontiers
  * otherwise               -> a Pareto-frontier DP run under a work
                               budget, falling back to a dense DP over
                               capacities or over values (whichever the
                               cost estimate prefers) if the frontier
                               grows too large

Exact reductions before the DP stage: for the capacity side only the
floor(W/w) most valuable items of each weight w are kept (more can never
be taken); for the value side only the lightest items of each value are
kept, capped where their combined weight would already exceed W (a
solution taking t items of one value can always swap in the t lightest).
Identical items are merged by binary splitting into O(log count) bundles.
"""

import os
from bisect import bisect_right


def _bundles_capacity(items, W):
    """Pseudo-items for the capacity side after exact reductions."""
    groups = {}
    for w, v in items:
        g = groups.get(w)
        if g is None:
            groups[w] = [v]
        else:
            g.append(v)
    bundles = []
    append = bundles.append
    for w, vs in groups.items():
        cap = W // w
        if len(vs) > cap:
            vs.sort(reverse=True)
            del vs[cap:]
        vs.sort()
        i = 0
        m = len(vs)
        while i < m:
            j = i + 1
            vi = vs[i]
            while j < m and vs[j] == vi:
                j += 1
            cnt = j - i
            k = 1
            while cnt:
                take = k if k <= cnt else cnt
                append((w * take, vi * take))
                cnt -= take
                k <<= 1
            i = j
    bundles.sort()
    return bundles


def _bundles_value(items, W):
    """Pseudo-items and total value for the value side."""
    groups = {}
    for w, v in items:
        g = groups.get(v)
        if g is None:
            groups[v] = [w]
        else:
            g.append(w)
    bundles = []
    append = bundles.append
    total_v = 0
    for v, ws in groups.items():
        ws.sort()
        s = 0
        keep = 0
        for w in ws:
            s += w
            if s > W:
                break
            keep += 1
        del ws[keep:]
        i = 0
        m = len(ws)
        while i < m:
            j = i + 1
            wi = ws[i]
            while j < m and ws[j] == wi:
                j += 1
            cnt = j - i
            k = 1
            while cnt:
                take = k if k <= cnt else cnt
                append((wi * take, v * take))
                cnt -= take
                k <<= 1
            i = j
        total_v += v * keep
    bundles.sort(key=lambda p: p[1])
    return bundles, total_v


def _frontier(bundles, W, budget):
    """Pareto-frontier DP.  Returns the optimum, or None if the work
    budget (counted in frontier states processed) is exceeded."""
    ws = [0]
    vs = [0]
    work = 0
    for w, v in bundles:
        work += len(ws)
        if work > budget:
            return None
        pairs = list(zip(ws, vs))
        pairs += [(x + w, y + v) for x, y in zip(ws, vs) if x + w <= W]
        pairs.sort()
        nws = []
        nvs = []
        wappend = nws.append
        vappend = nvs.append
        best_v = -1
        for x, y in pairs:
            if y > best_v:
                wappend(x)
                vappend(y)
                best_v = y
        ws = nws
        vs = nvs
    return vs[-1]


def _dp_capacity(bundles, width):
    """dp[c] stores (best value at exact weight c) + 1; 0 = unreachable."""
    dp = [0] * (width + 1)
    dp[0] = 1
    reach = 0
    for w, v in bundles:
        if w > width:
            continue
        reach += w
        hi = reach if reach < width else width
        seg = dp[w:hi + 1]
        dp[w:hi + 1] = [a if a >= b + v or b == 0 else b + v
                        for a, b in zip(seg, dp)]
    return max(dp) - 1


def _dp_value(bundles, W, total_v):
    """dp[v] = lightest weight reaching value v (W + 1 = unreachable)."""
    INF = W + 1
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    reach = 0
    for w, v in bundles:
        reach += v
        hi = reach if reach < total_v else total_v
        seg = dp[v:hi + 1]
        dp[v:hi + 1] = [a if a <= b + w else b + w for a, b in zip(seg, dp)]
    for val in range(total_v, -1, -1):
        if dp[val] <= W:
            return val
    return 0


def _prune(pairs):
    pairs.sort()
    pruned = []
    append = pruned.append
    best_v = -1
    for x, y in pairs:
        if y > best_v:
            append((x, y))
            best_v = y
    return pruned


def _half_frontier(half, W):
    pairs = [(0, 0)]
    items = sorted(half, reverse=True)
    for i, (w, v) in enumerate(items):
        pairs += [(x + w, y + v) for x, y in pairs if x + w <= W]
        pairs = _prune(pairs)
        if len(pairs) > 6000:
            # Pruning has stopped paying (nearly every subset is Pareto
            # optimal); enumerate the rest plainly and prune once.  The
            # list stays bounded by the half's 2^k subsets.
            for w, v in items[i + 1:]:
                pairs += [(x + w, y + v) for x, y in pairs if x + w <= W]
            return _prune(pairs)
    return pairs


def _mitm(items, W):
    n = len(items)
    half = n // 2
    left = _half_frontier(items[:half], W)
    right = _half_frontier(items[half:], W)
    if len(left) > len(right):
        left, right = right, left
    ws = [x for x, y in right]
    vs = [y for x, y in right]
    best = 0
    br = bisect_right
    for x, y in left:
        cand = y + vs[br(ws, W - x) - 1]
        if cand > best:
            best = cand
    return best


def solve_case(items, W):
    n = len(items)
    if n == 0:
        return 0
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    width = W if W < total_w else total_w
    cost_cap = n * width
    cost_val = n * total_v
    if n <= 30 and cost_cap > 400 and cost_val > 400:
        return _mitm(items, W)
    if cost_cap <= cost_val:
        bundles = _bundles_capacity(items, W)
        # A frontier state costs far more than a DP cell, so only let
        # the frontier run when it stays tiny against the DP's size.
        budget = len(bundles) * width // 100
        if budget > 250:
            # Heaviest bundles first keeps the frontier smallest; the
            # dense DP below prefers the ascending order bundles has.
            ans = _frontier(bundles[::-1], W, budget)
            if ans is not None:
                return ans
        return _dp_capacity(bundles, width)
    bundles, kept_v = _bundles_value(items, W)
    budget = len(bundles) * kept_v // 100
    if budget > 250:
        ans = _frontier(bundles[::-1], W, budget)
        if ans is not None:
            return ans
    return _dp_value(bundles, W, kept_v)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or os.environ.get(
        "INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.environ.get(
        "OUTPUT_DIR", "/output")
    name = None
    for entry in sorted(os.listdir(in_dir)):
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    nums = list(map(int, data.split()))
    t = nums[0]
    pos = 1
    answers = []
    append = answers.append
    for _ in range(t):
        n = nums[pos]
        W = nums[pos + 1]
        pos += 2
        items = []
        iappend = items.append
        for _ in range(n):
            w = nums[pos]
            v = nums[pos + 1]
            pos += 2
            if w <= W and v:
                iappend((w, v))
        append(solve_case(items, W))
    out = "\n".join(map(str, answers)) + "\n"
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as f:
        f.write(out)


if __name__ == "__main__":
    main()
