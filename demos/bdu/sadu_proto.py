#!/usr/bin/env python3
"""sadu selection prototype (bdu 51163, muse 51579 ruling A).
Standalone model, no sala repo dependency. Port target for sala landing.
Model M: pin=name-min, rest=readdir order, 3way first-pivot qsel,
comparator 27-bit table [9,10,11,18,19,20,26], top-level small-rest
fallback (rest<=3). Original model = M without fallback (switch)."""
BITS = [9, 10, 11, 18, 19, 20, 26]
TAB = [i in BITS for i in range(27)]
def sgn(a, b): return (a > b) - (a < b)
def tidx(a, b):
    return (sgn(a[1], b[1]) + 1) * 9 + (sgn(a[0], b[0]) + 1) * 3 + (sgn(a[2], b[2]) + 1)
def less(mat, a, b): return TAB[mat[a][b]]
def _fallback(arr, lo, hi, k, mat):
    if k == lo:
        m = lo
        for i in range(lo + 1, hi + 1):
            if less(mat, arr[i], arr[m]): m = i
        arr[lo], arr[m] = arr[m], arr[lo]
        return
    for pos in range(lo + 1, k + 1):
        m = pos
        for i in range(pos + 1, hi + 1):
            if less(mat, arr[i], arr[m]): m = i
        arr[pos], arr[m] = arr[m], arr[pos]
def _fam3way(arr0, t, mat, fallback_on):
    arr = list(arr0)
    lo, hi = 0, len(arr) - 1
    if hi < 0: return arr
    k = max(0, min(t - 1, hi))
    guard = 0; first = True
    while lo < hi:
        guard += 1
        if guard > 200: break
        if fallback_on and hi - lo + 1 <= 3 and first:
            _fallback(arr, lo, hi, k, mat); break
        first = False
        piv = arr[lo]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            if less(mat, arr[i], piv):
                arr[lt], arr[i] = arr[i], arr[lt]; lt += 1; i += 1
            elif less(mat, piv, arr[i]):
                arr[i], arr[gt] = arr[gt], arr[i]; gt -= 1
            else: i += 1
        if k < lt: hi = lt - 1
        elif k > gt:
            if gt + 1 <= lo: break
            lo = gt + 1
        else: break
    return arr[:t]
def sadu_select(dirs, t, fallback_on=True):
    """dirs: list of (name, size) in readdir order. Returns selected names (sorted)."""
    d = [(n, s, i) for i, (n, s) in enumerate(dirs)]
    n = len(d)
    if t <= 0 or n == 0: return []
    if t >= n: return sorted(x[0] for x in d)
    if t == 1:
        # GT name-mode top-1 is the exact size argmax (no pin):
        # size desc, name asc, walk index (live differential
        # 2026-12-13, 70/70 flat cases).
        return [sorted(d, key=lambda x: (-x[1], x[0], x[2]))[0][0]]
    mat = [[tidx(d[i], d[j]) for j in range(n)] for i in range(n)]
    nameorder = sorted(range(n), key=lambda i: d[i][0])
    pin = nameorder[0]
    rest = [x for x in range(n) if x != pin]
    sel = [pin] + _fam3way(rest, t - 1, mat, fallback_on)
    return sorted(d[i][0] for i in sel)
