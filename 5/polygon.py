import numpy as np

from clip import EPS

DELTA = 1e-5


def edges(contours):
    return [(np.array(c[i], float), np.array(c[(i + 1) % len(c)], float)) for c in contours for i in range(len(c))]


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def inside(p, segments):
    result = False
    for a, b in segments:
        if (a[1] > p[1]) != (b[1] > p[1]):
            if p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
                result = not result
    return result


def split(segments):
    fragments = {}
    for a, b in segments:
        r = b - a
        square = r @ r
        if square < EPS ** 2:
            continue
        cuts = [0.0, 1.0]
        for c, d in segments:
            s = d - c
            den = cross(r, s)
            if abs(den) > EPS:
                t, u = cross(c - a, s) / den, cross(c - a, r) / den
                if -EPS <= u <= 1 + EPS:
                    cuts.append(t)
            elif abs(cross(c - a, r)) < EPS * np.sqrt(square):
                cuts += [(c - a) @ r / square, (d - a) @ r / square]
        cuts = sorted(t for t in cuts if -EPS <= t <= 1 + EPS)
        for t0, t1 in zip(cuts, cuts[1:]):
            p, q = (tuple(np.round(a + r * t, 6) + 0.0) for t in (t0, t1))
            if p != q:
                fragments[frozenset((p, q))] = (p, q)
    return list(fragments.values())


def intersect(subject, clipper):
    a, b = edges(subject), edges(clipper)
    border = []
    for p, q in split(a + b):
        p1, q1 = np.array(p), np.array(q)
        middle, direction = (p1 + q1) / 2, q1 - p1
        normal = np.array((-direction[1], direction[0])) / np.linalg.norm(direction) * DELTA
        left, right = (inside(m, a) and inside(m, b) for m in (middle + normal, middle - normal))
        if left != right:
            border.append((p, q))
    links = {}
    for number, (p, q) in enumerate(border):
        links.setdefault(p, []).append((q, number))
        links.setdefault(q, []).append((p, number))
    used, result = set(), []
    for number, (p, q) in enumerate(border):
        if number in used:
            continue
        used.add(number)
        contour, current = [p], q
        while True:
            if current in contour:
                at = contour.index(current)
                if len(contour) - at > 2:
                    result.append(contour[at:])
                del contour[at + 1:]
            else:
                contour.append(current)
            step = next(((v, k) for v, k in links[current] if k not in used), None)
            if step is None:
                break
            current = step[0]
            used.add(step[1])
    return result
