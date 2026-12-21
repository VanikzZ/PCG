import json
import math
import sys
from pathlib import Path

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
LETTERS = json.loads((ROOT / "letters.json").read_text(encoding="utf-8"))


def build_letter(name, depth=1.0):
    vertices, edges = [], []
    for contour in LETTERS[name]:
        start, n = len(vertices), len(contour)
        for z in (depth / 2, -depth / 2):
            vertices += [[x, y, z, 1.0] for x, y in contour]
        for i in range(n):
            j = (i + 1) % n
            edges.append((start + i, start + j))
            edges.append((start + n + i, start + n + j))
            edges.append((start + i, start + n + i))
    return vertices, edges


def multiply(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def apply(matrix, vertex):
    return [sum(matrix[i][k] * vertex[k] for k in range(4)) for i in range(4)]


def identity():
    return [[float(i == j) for j in range(4)] for i in range(4)]


def translation(x, y, z):
    m = identity()
    m[0][3], m[1][3], m[2][3] = x, y, z
    return m


def scaling(x, y, z):
    m = identity()
    m[0][0], m[1][1], m[2][2] = x, y, z
    return m


def rotation(point, direction, degrees):
    length = math.sqrt(sum(v * v for v in direction))
    if length < 1e-9:
        raise ValueError("Направление оси не может быть нулевым")
    x, y, z = (v / length for v in direction)
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    t = 1 - c
    r = [
        [t * x * x + c, t * x * y - s * z, t * x * z + s * y, 0],
        [t * x * y + s * z, t * y * y + c, t * y * z - s * x, 0],
        [t * x * z - s * y, t * y * z + s * x, t * z * z + c, 0],
        [0, 0, 0, 1],
    ]
    return multiply(translation(*point), multiply(r, translation(*(-v for v in point))))


PROJECTIONS = {"Oxy": (0, 1), "Oxz": (0, 2), "Oyz": (1, 2)}


def projection(plane):
    m = identity()
    missing = 3 - sum(PROJECTIONS[plane])
    m[missing][missing] = 0.0
    return m


def format_matrix(matrix):
    return "\n".join(" ".join(f"{v + 0.0:7.3f}" if abs(v) > 5e-4 else f"{0:7.3f}" for v in row) for row in matrix)
