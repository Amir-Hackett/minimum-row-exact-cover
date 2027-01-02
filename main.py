"""Minimum-row exact cover.

The file is read at once and turned into row masks in bulk, a block of about
8 KB of text at a time so that the work stays small and reuses the same memory:
arithmetic on the text as one whole number makes every number one byte and
every line a 4-byte record (see convert), each instance's columns are relabelled
rarest first, and the masks of all rows of a block come from strided slices
(see bulk). Text in another form (a header with R <= 4) goes to the reader of
the earlier version, which takes any valid text (see instances).
A row whose columns equal an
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
# 64 added when the token ends a line. Built only when this reader is used.
CODE = {}
POST = {}


def tables():
    for a in range(45):
        s = str(a).encode()
        CODE[s] = a
        CODE[s + b"\n"] = a | 64
        for b in range(45):
            t = s + b"\n" + str(b).encode()
            CODE[t] = a | 64
            POST[t] = b


ENDS = bytes(1 if x & 64 else 0 for x in range(256))
LOW6 = bytes(x & 63 for x in range(256))
BITS = [1 << x for x in range(64)]
W = [1 << (43 - i) for i in range(44)]  # row i at bit 43 - i
WR = [tuple(W[r - 1::-1]) if r else () for r in range(45)]  # rows r-1 .. 0
REV = [bytes(range(c - 1, -1, -1)) for c in range(23)]
IDX = [str(i) for i in range(44)]
T01 = bytes.maketrans(b"01", b"\x00\x01")

# Bulk layout (see convert). TA: digit d -> 0x10 + d, LF -> 0x80, space -> 0.
TA = bytearray(256)
for _a in range(10):
    TA[48 + _a] = 0x10 + _a
TA[10] = 0x80
TA = bytes(TA)
# a line's first number carries 0x40: 0x51..0x54 is a row's count, 0x55 and up
# a header's R (>= 5), which TO folds into the one marker 0x55
TO = bytes(0x55 if 0x55 <= x < 0x80 else x for x in range(256))
ISH = bytes(x == 0x55 for x in range(256))
SUB16 = bytes((x - 16) & 255 for x in range(256))
RNG = [range(16, 16 + c) for c in range(23)]
# TB[b]: a relabelled column byte -> byte b of its bit; fillers and markers -> 0
TB = [bytes((1 << x >> 8 * b) & 255 if x < 22 else 0 for x in range(256)) for b in range(3)]
sub1 = (-1).__add__
add1 = (1).__add__
FULL = [(1 << c) - 1 for c in range(23)]
BITSL = [BITS[:c + 1] for c in range(23)]
LB = 8192  # bytes of text per bulk block: small blocks touch few fresh pages
ONEB = LB + 4096
ONES = int.from_bytes(b"\x01" * ONEB, "little")


BLOCK = 16384  # bytes of text laid out at a time, so the work lists stay small


def instances(data):
    """Yield (row masks, R, C, rows holding the rarest column) per instance.

    The text goes in blocks of whole lines; a block's unfinished instance is
    carried into the next. Each block is prefixed with a dummy line "0", so
    line 0 is never an instance's and line h >= 1 starts the next one.
    """
    if not CODE:
        tables()
    nl = data.index(b"\n")
    t = int(data[:nl])
    pos = nl + 1
    n = len(data)
    rest = b""
    while t:
        cut = data.find(b"\n", pos + BLOCK) + 1 or n
        toks = (b"0\n" + rest + data[pos:cut]).split(b" ")
        pos = cut
        c2 = bytes(map(CODE.__getitem__, toks))
        ends = c2.translate(ENDS)  # 1 at the token that ends a line
        bnd = list(compress(range(len(toks)), ends))  # line ends
        codes = c2.translate(LOW6)
        nlines = len(bnd)
        # Relabel each instance's columns, rarest first, as the highest bits: the
        # rows holding the highest open column are then one run of sorted masks.
        pieces = [codes[0:1]]
        hdr = []
        h = 1  # line h is an instance's "R C"
        while t and h < nlines:
            r = POST[toks[bnd[h - 1]]]
            if h + r >= nlines:  # its last row is in the next block
                break
            c = codes[bnd[h]]
            seg = codes[bnd[h]:bnd[h + r] + 1]
            order = sorted(range(c), key=seg.count)
            pieces.append(seg.translate(bytes.maketrans(bytes(order), REV[c])))
            hdr.append((h, r, c, seg.count(order[0])))
            h += r + 1
            t -= 1
        if h < nlines:
            j = bnd[h - 1]
            tok = toks[j]
            rest = tok[tok.index(b"\n") + 1:] + b" " + b" ".join(toks[j + 1:])
        else:
            rest = b""
        if not hdr and pos >= n:
            raise ValueError("input ends inside an instance")
        # every line's mask from prefix sums of the tokens' bits
        # (the pieces end at the last token of line h - 1, so PB has h entries)
        PB = list(compress(accumulate(map(BITS.__getitem__, b"".join(pieces))), ends))
        M = list(map(sub, PB[1:], PB))  # M[j - 1]: mask of line j
        for h, r, c, rare in hdr:
            yield M[h + r - 1:h - 1:-1], r, c, rare  # rows R-1 down to 0


def convert(body):
    """Lay out text that starts with an LF and ends before one as 4-byte records.

    The text is one whole number with a byte per character. Arithmetic on it
    finds the tens digits (a digit before a digit) and adds ten times each into
    its units byte, flags every line's first number with 0x40, and marks the
    tens digits and the LFs for deletion, so after one translate every number is
    one byte. A row "k c1 .. ck" becomes its columns, after 0x50+k and 3 - k
    fillers 0xFE when k < 4 (a count of 4 is deleted); a header "R C" becomes
    0x55, two fillers and C.
    """
    n = len(body)
    V = int.from_bytes(body.translate(TA), "little")
    one = ONES >> 8 * (ONEB - n)
    D = V >> 4 & one  # digits
    L = V >> 7 & one  # LFs
    TEN = D & D >> 8
    FD = L << 8 & one  # a line's first digit
    FT = FD & TEN
    # ten times each tens digit into the byte after it; 0x40 onto the first
    # number's units digit (FD + 255 FT moves a tens digit's flag one byte on)
    V += (V & TEN * 15) * 2560 + (FD + FT * 255) * 64
    V |= TEN * 255
    s = V.to_bytes(n, "little").translate(TO, b"\x00\xff\x54\x80")
    return s.replace(b"\x51", b"\x51\xfe\xfe").replace(b"\x52", b"\x52\xfe").replace(b"\x55", b"\x55\xfe\xfe")


def bulk(data):
    """Yield what instances yields, with the layout done in bulk.

    Text that is not in the form this takes (a header with R <= 4 reads as a
    row, so fewer headers than T are found) raises ValueError. Each block of
    records is relabelled rarest first a whole instance at a time, then every
    row's mask comes from strided slices: a slice per column place, a table per
    mask byte, the places summed as whole numbers. R is the distance between
    headers, so the block's last instance is carried into the next block.
    """
    nl = data.index(b"\n")
    t = int(data[:nl])
    n = len(data) - 1
    if data[n] != 10:
        raise ValueError
    pos = nl
    carry = b""
    while pos < n:
        q = data.find(b"\n", pos + LB)
        if q < 0:
            q = n
        S = carry + convert(data[pos:q])
        pos = q
        N = len(S) // 4
        fl = S[0::4].translate(ISH)
        H = list(compress(range(N), fl))  # header records
        if len(S) != 4 * N or not H or H[0]:
            raise ValueError
        if pos < n:
            carry = S[4 * H[-1]:]
        else:
            H.append(N)
        Cs = bytes(compress(S[3::4], fl)).translate(SUB16)
        pieces = []
        app = pieces.append
        for h, e, c in zip(H, H[1:], Cs):
            seg = S[4 * h:4 * e]  # the header (C is 16 + c, never relabelled) and rows
            app(seg.translate(bytes.maketrans(bytes(sorted(RNG[c], key=seg.count)), REV[c])))
        RS = b"".join(pieces)
        nr = len(RS) // 4
        buf = bytearray(4 * nr)
        Q = [RS[p::4] for p in range(4)]
        for b in range(3):
            tb = TB[b]
            x = (int.from_bytes(Q[0].translate(tb), "little") + int.from_bytes(Q[1].translate(tb), "little")
                 + int.from_bytes(Q[2].translate(tb), "little") + int.from_bytes(Q[3].translate(tb), "little"))
            buf[b::4] = x.to_bytes(nr, "little")
        M = memoryview(buf).cast("I").tolist()
        Rs = list(map(sub, H[1:], map(add1, H)))
        t -= len(Rs)
        if max(Rs, default=0) > 44:  # a header read as a row joined two instances
            raise ValueError
        # rows R-1 down to 0 of each instance; a column no row holds is the
        # rarest, the top bit, and no row takes it, so the flag is always 1
        yield from zip(map(M.__getitem__, map(slice, map(sub1, H[1:]), H, repeat(-1))),
                       Rs, Cs, repeat(1))
    if t:
        raise ValueError


def solve_all(data):
    try:
        return solve(bulk(data))
    except (ValueError, IndexError):  # text the bulk layout does not take: read it line by line
        return solve(instances(data))


def solve(insts):
    out = []
    app = out.append
    for ms, r, c, rare in insts:
        if not rare:  # a column that no row holds
            app("-1")
            continue
        d = dict(zip(ms, WR[r]))  # rows from the last: of equal rows the lowest index
        full = FULL[c]
        w = d.get(full)
        if w is not None:
            app(IDX[44 - w.bit_length()])
            continue
        keys = sorted(d)
        st = list(map(bisect_left, repeat(keys, c + 1), BITSL[c]))
        states = {full: 0}  # level 0; full is no row (d.get above)
        dk = d.keys()
        while True:
            nxt = {}
            sd = nxt.setdefault
            for o, s in states.items():
                hb = o.bit_length()
                for nm in keys[st[hb - 1]:st[hb]]:  # the rows whose top column is hb - 1
                    k = o ^ nm
                    if not k & nm:  # nm lies within the open set o
                        v = s | d[nm]
                        if sd(k, v) < v:
                            nxt[k] = v
            if not nxt:
                app("-1")
                break
            states = nxt
            hit = dk & states.keys()  # open set is itself a row: cover found
            if hit:
                best = max([states[o] | d[o] for o in hit])
                app(" ".join(compress(IDX, format(best, "044b").encode().translate(T01))))
                break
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
    os._exit(0)  # the output is closed; skip freeing every object one by one


if __name__ == "__main__":
    main()
