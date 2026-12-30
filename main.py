"""Minimum-row exact cover.

For each instance: rows become bit masks over the columns; a row whose columns equal
an earlier row's is dropped (the earlier, lower index is the only one that can be in
the best answer). The search goes level by level: a level is a number of rows taken,
a state is the set of columns still open, and each state keeps the best set of rows
leading to it, packed in one integer with row i at bit 43 - i, so that among sets of
equal size the better list is the larger integer. A state only takes the rows that
hold its first open column (columns ordered rarest first). The first level at which
some state's open set is itself a row gives the answer.
"""
import os
import sys


def solve(r, c, rows):
    full = (1 << c) - 1
    masks = {}
    union = 0
    for i in range(r):
        m = rows[i]
        union |= m
        if m not in masks:
            masks[m] = i
    if union != full:
        return None
    if full in masks:
        return [masks[full]]
    # rarest column first
    cnt = [0] * c
    for m in masks:
        for b in range(c):
            if m >> b & 1:
                cnt[b] += 1
    order = sorted(range(c), key=lambda b: cnt[b])
    pos = [0] * c
    for p, b in enumerate(order):
        pos[b] = p
    # remap masks so that bit p is the p-th rarest column
    by_low = [[] for _ in range(c)]
    final = {}
    for m, i in masks.items():
        nm = 0
        for b in range(c):
            if m >> b & 1:
                nm |= 1 << pos[b]
        low = (nm & -nm).bit_length() - 1
        by_low[low].append((nm, 1 << (43 - i)))
        final[nm] = 1 << (43 - i)
    full = (1 << c) - 1
    states = {full: 0}
    while states:
        best = -1
        for o, s in states.items():
            w = final.get(o)
            if w is not None and s | w > best:
                best = s | w
        if best >= 0:
            return [43 - b for b in range(43, -1, -1) if best >> b & 1]
        nxt = {}
        for o, s in states.items():
            low = (o & -o).bit_length() - 1
            for nm, w in by_low[low]:
                if nm & o == nm:
                    k = o ^ nm
                    v = s | w
                    if nxt.get(k, -1) < v:
                        nxt[k] = v
        states = nxt
    return None


def main():
    ind = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    outd = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = [f for f in os.listdir(ind) if f.endswith(".in")][0]
    with open(os.path.join(ind, name), "rb") as fh:
        nums = list(map(int, fh.read().split()))
    t = nums[0]
    p = 1
    out = []
    for _ in range(t):
        r = nums[p]
        c = nums[p + 1]
        p += 2
        rows = []
        for _ in range(r):
            k = nums[p]
            m = 0
            for x in nums[p + 1:p + 1 + k]:
                m |= 1 << x
            rows.append(m)
            p += k + 1
        ans = solve(r, c, rows)
        out.append("-1" if ans is None else " ".join(map(str, ans)))
    with open(os.path.join(outd, name[:-3] + ".out"), "w") as fh:
        fh.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
