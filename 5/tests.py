import numpy as np

import clip
import polygon

w = np.array([0.0, 0.0, 10.0, 10.0])
square = np.array([(0, 0), (10, 0), (10, 10), (0, 10)], float)
CASES = [
    ("На границе окна", (-5, 0, 15, 0), (0, 0, 10, 0)),
    ("Точка в вершине", (10, 10, 10, 10), (10, 10, 10, 10)),
    ("Точка снаружи", (11, 11, 11, 11), None),
    ("Через две вершины", (-5, -5, 15, 15), (0, 0, 10, 10)),
    ("Касание вершины", (-5, 5, 5, -5), (0, 0, 0, 0)),
    ("Параллелен снаружи", (-5, 12, 15, 12), None),
    ("Мимо угла", (-5, 4, 4, -5), None),
]
for name, segment, expected in CASES:
    for kind, function in enumerate((clip.midpoint, clip.cohen_sutherland, clip.liang_barsky, clip.cyrus_beck)):
        result = function(*map(float, segment), square if kind == 3 else w)
        ok = not result[0] if expected is None else result[0] and np.allclose(result[1:5], expected, atol=1e-5)
        print("OK " if ok else "ERR", name, clip.ALGORITHMS[kind])
        assert ok, result


def area(contours):
    total = 0.0
    for i, c in enumerate(contours):
        p = np.array(c)
        value = abs(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1))) / 2
        depth = sum(polygon.inside((p[0] + p[1]) / 2, polygon.edges([o])) for j, o in enumerate(contours) if i != j)
        total += -value if depth % 2 else value
    return total


POLYGONS = [
    ("Вершины на отсекателе", [[(0, 0), (10, 0), (5, 5)]], 25),
    ("Дыра", [[(-5, -5), (15, -5), (15, 15), (-5, 15)], [(2, 2), (8, 2), (8, 8), (2, 8)]], 64),
    ("Распад на части", [[(-2, 2), (12, 2), (12, 4), (-1, 4), (-1, 6), (12, 6), (12, 8), (-2, 8)]], 40),
    ("Самопересечение", [[(0, 0), (10, 10), (10, 0), (0, 10)]], 50),
]
for name, subject, expected in POLYGONS:
    result = polygon.intersect(subject, [square])
    print(name, len(result), area(result))
    assert abs(area(result) - expected) < 1e-3
