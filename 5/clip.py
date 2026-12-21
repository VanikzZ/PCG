import numpy as np
from numba import njit

EPS = 1e-7
NONE = (False, 0.0, 0.0, 0.0, 0.0)


@njit
def outcode(x, y, w):
    return (x < w[0] - EPS) * 1 | (x > w[2] + EPS) * 2 | (y < w[1] - EPS) * 4 | (y > w[3] + EPS) * 8


@njit
def midpoint(x1, y1, x2, y2, w):
    ops = 0
    low, high = 2.0, -1.0
    length = max(abs(x2 - x1), abs(y2 - y1))
    stack = [(0.0, 1.0, x1, y1, x2, y2)]
    while len(stack) > 0:
        ta, tb, ax, ay, bx, by = stack.pop()
        ca, cb = outcode(ax, ay, w), outcode(bx, by, w)
        if ca & cb:
            continue
        if ta >= low and tb <= high:
            continue
        if ca | cb == 0 or (tb - ta) * length < EPS:
            if ca == 0 or cb == 0 or ca | cb == 0:
                low, high = min(low, ta), max(high, tb)
            continue
        tm, mx, my = (ta + tb) * 0.5, (ax + bx) * 0.5, (ay + by) * 0.5
        ops += 3
        stack.append((ta, tm, ax, ay, mx, my))
        stack.append((tm, tb, mx, my, bx, by))
    if high < low:
        return False, 0.0, 0.0, 0.0, 0.0, ops
    ops += 4
    return True, x1 + (x2 - x1) * low, y1 + (y2 - y1) * low, x1 + (x2 - x1) * high, y1 + (y2 - y1) * high, ops


@njit
def cohen_sutherland(x1, y1, x2, y2, w):
    ops = 0
    for step in range(8):
        c1, c2 = outcode(x1, y1, w), outcode(x2, y2, w)
        if c1 | c2 == 0:
            return True, x1, y1, x2, y2, ops
        if c1 & c2:
            break
        c = c1 if c1 else c2
        if c & 3:
            x = w[0] if c & 1 else w[2]
            y = y1 + (y2 - y1) * (x - x1) / (x2 - x1)
        else:
            y = w[1] if c & 4 else w[3]
            x = x1 + (x2 - x1) * (y - y1) / (y2 - y1)
        ops += 2
        if c == c1:
            x1, y1 = x, y
        else:
            x2, y2 = x, y
    return False, 0.0, 0.0, 0.0, 0.0, ops


@njit
def liang_barsky(x1, y1, x2, y2, w):
    dx, dy = x2 - x1, y2 - y1
    low, high, ops = 0.0, 1.0, 0
    for p, q in ((-dx, x1 - w[0]), (dx, w[2] - x1), (-dy, y1 - w[1]), (dy, w[3] - y1)):
        if abs(p) < EPS:
            if q < -EPS:
                return False, 0.0, 0.0, 0.0, 0.0, ops
        else:
            t = q / p
            ops += 1
            if p < 0:
                low = max(low, t)
            else:
                high = min(high, t)
    if low > high + EPS:
        return False, 0.0, 0.0, 0.0, 0.0, ops
    ops += 4
    return True, x1 + low * dx, y1 + low * dy, x1 + high * dx, y1 + high * dy, ops


@njit
def cyrus_beck(x1, y1, x2, y2, poly):
    dx, dy = x2 - x1, y2 - y1
    low, high, ops = 0.0, 1.0, 0
    n = poly.shape[0]
    for i in range(n):
        ex, ey = poly[(i + 1) % n, 0] - poly[i, 0], poly[(i + 1) % n, 1] - poly[i, 1]
        num = ex * (y1 - poly[i, 1]) - ey * (x1 - poly[i, 0])
        den = ex * dy - ey * dx
        ops += 4
        if abs(den) < EPS:
            if num < -EPS:
                return False, 0.0, 0.0, 0.0, 0.0, ops
        else:
            t = -num / den
            ops += 1
            if den > 0:
                low = max(low, t)
            else:
                high = min(high, t)
    if low > high + EPS:
        return False, 0.0, 0.0, 0.0, 0.0, ops
    ops += 4
    return True, x1 + low * dx, y1 + low * dy, x1 + high * dx, y1 + high * dy, ops


def convex_ccw(points):
    p = np.array(points, np.float64)
    a = np.roll(p, -1, 0) - p
    b = np.roll(a, -1, 0)
    cross = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    turn = np.arctan2(cross, (a * b).sum(1)).sum()
    if len(p) < 3 or not (np.all(cross >= -EPS) or np.all(cross <= EPS)) or abs(abs(turn) - 2 * np.pi) > 1e-3:
        raise ValueError("Отсекатель должен быть выпуклым многоугольником")
    return p if turn > 0 else p[::-1].copy()


ALGORITHMS = ["Средней точки", "Сазерленд-Коэн", "Лианг-Барски", "Сайрус-Бек (многоугольник)"]


@njit
def clip_many(data, ids, w, poly, kind, out, count):
    ops = 0
    for i in ids:
        x1, y1, x2, y2 = data[i]
        if outcode(x1, y1, w) & outcode(x2, y2, w):
            continue
        if kind == 0:
            r = midpoint(x1, y1, x2, y2, w)
        elif kind == 1:
            r = cohen_sutherland(x1, y1, x2, y2, w)
        elif kind == 2:
            r = liang_barsky(x1, y1, x2, y2, w)
        else:
            r = cyrus_beck(x1, y1, x2, y2, poly)
        ops += r[5]
        if r[0]:
            out[count] = (r[1], r[2], r[3], r[4])
            count += 1
    return count, ops
