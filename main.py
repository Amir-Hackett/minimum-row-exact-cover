"""Minimum-row exact cover.

The whole file is read at once and turned into row masks in bulk (see solve_all),
with each instance's columns relabelled rarest first. A row whose columns equal an
earlier row's is dropped as a finisher (the earlier, lower index is the only one
that can be in the best answer). The search goes level by level: a level is a
number of rows taken, a state is the set of columns still open, and each state
keeps the best set of rows leading to it, packed in one integer with row i at bit
43 - i, so that among sets of equal size the better list is the larger integer
(the lowest row of their symmetric difference is the highest differing bit, and
adding the same disjoint rows to both keeps that difference). A state only takes
the rows that hold its first open column. The first level at which some state's
open set is itself a row gives the answer.
"""
import gc
import os
from bisect import bisect_left
from itertools import accumulate, compress, repeat
from operator import sub

# Splitting the text on spaces alone leaves a newline inside the token that ends
# each line ("5\n2": last column 5 of a row, then the first number of the next
# line). CODE maps every possible token to the number before its newline, with
# 64 added when the token ends a line.
CODE = {}
POST = {}
for _a in range(45):
    _s = str(_a).encode()
    CODE[_s] = _a
    CODE[_s + b"\n"] = _a | 64
    for _b in range(45):
        _t = _s + b"\n" + str(_b).encode()
        CODE[_t] = _a | 64
        POST[_t] = _b
ENDS = bytes(1 if x & 64 else 0 for x in range(256))
LOW6 = bytes(x & 63 for x in range(256))
BITS = [1 << x for x in range(64)]
W = [1 << (43 - i) for i in range(44)]  # row i at bit 43 - i
REV = [bytes(range(c - 1, -1, -1)) for c in range(23)]
IDX = [str(i) for i in range(44)]
T01 = bytes.maketrans(b"01", b"\x00\x01")


def solve_all(data):
    nl = data.index(b"\n")
    t = int(data[:nl])
    toks = data.split(b" ")
    toks[0] = b"0\n" + toks[0][nl + 1:]
    c2 = bytes(map(CODE.__getitem__, toks))
    bnd = list(compress(range(len(toks)), c2.translate(ENDS)))  # line ends
    codes = c2.translate(LOW6)
    # Relabel each instance's columns, rarest first, as the highest bits: the
    # rows holding the highest open column are then one run of sorted masks.
    pieces = [codes[0:1]]
    hdr = []
    h = 1  # line 0 is T; line h is an instance's "R C"
    for _ in range(t):
        r = POST[toks[bnd[h - 1]]]
        c = codes[bnd[h]]
        seg = codes[bnd[h]:bnd[h + r] + 1]
        order = sorted(range(c), key=seg.count)
        pieces.append(seg.translate(bytes.maketrans(bytes(order), REV[c])))
        hdr.append((h, r, c, seg.count(order[0])))
        h += r + 1
    # every line's mask from prefix sums of the tokens' bits
    P = list(accumulate(map(BITS.__getitem__, b"".join(pieces))))
    PB = list(map(P.__getitem__, bnd))
    M = list(map(sub, PB[1:], PB))  # M[j - 1]: mask of line j
    out = []
    app = out.append
    for h, r, c, rare in hdr:
        if not rare:  # a column that no row holds
            app("-1")
            continue
        ms = M[h:h + r]
        d = dict(zip(ms[::-1], W[r - 1::-1]))  # of equal rows the lowest index
        full = (1 << c) - 1
        w = d.get(full)
        if w is not None:
            app(IDX[44 - w.bit_length()])
            continue
        keys = sorted(d)
        items = list(zip(keys, map(d.__getitem__, keys)))
        st = list(map(bisect_left, repeat(keys, c + 1), BITS[:c + 1]))
        states = {full: 0}
        dk = d.keys()
        while True:
            hit = dk & states.keys()  # open set is itself a row: cover found
            if hit:
                best = max([states[o] | d[o] for o in hit])
                app(" ".join(compress(IDX, format(best, "044b").encode().translate(T01))))
                break
            nxt = {}
            get = nxt.get
            for o, s in states.items():
                hb = o.bit_length()
                for nm, w in items[st[hb - 1]:st[hb]]:
                    if nm & o == nm:
                        k = o ^ nm
                        v = s | w
                        if get(k, -1) < v:
                            nxt[k] = v
            if not nxt:
                app("-1")
                break
            states = nxt
    return "\n".join(out) + "\n"


def main():
    gc.disable()
    ind = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    outd = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = [f for f in os.listdir(ind) if f.endswith(".in")][0]
    with open(os.path.join(ind, name), "rb") as fh:
        data = fh.read()
    with open(os.path.join(outd, name[:-3] + ".out"), "w") as fh:
        fh.write(solve_all(data))


if __name__ == "__main__":
    main()
