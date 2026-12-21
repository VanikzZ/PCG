import time

import numpy as np
from numba import njit

import engine


@njit
def run_lines(grid, data, kind):
    for i in range(data.shape[0]):
        x0, y0, x1, y1 = data[i]
        if kind == 0:
            engine.step_line(grid, x0, y0, x1, y1)
        elif kind == 1:
            engine.dda_line(grid, x0, y0, x1, y1)
        elif kind == 2:
            engine.bresenham_line(grid, x0, y0, x1, y1)
        elif kind == 3:
            engine.wu_line(grid, x0, y0, x1, y1)
        else:
            engine.castle_pitteway_line(grid, x0, y0, x1, y1)


@njit
def run_circles(grid, radii):
    for r in radii:
        engine.bresenham_circle(grid, 0, 0, r)


def fan(count, length):
    angle = np.random.default_rng(1).uniform(0, 2 * np.pi, count)
    data = np.zeros((count, 4), np.int64)
    data[:, 2] = np.rint(length * np.cos(angle))
    data[:, 3] = np.rint(length * np.sin(angle))
    return data


def measure(function, *args):
    best = float("inf")
    for _ in range(3):
        grid = np.zeros((1001, 1001))
        start = time.perf_counter()
        function(grid, *args)
        best = min(best, time.perf_counter() - start)
    return best * 1000


def benchmark(progress=lambda value: None):
    for kind in range(5):
        run_lines(np.zeros((11, 11)), fan(8, 3), kind)
    run_circles(np.zeros((11, 11)), np.array([3]))
    names = list(engine.LINES)
    counts = [20000, 40000, 60000, 80000, 100000]
    lengths = [10, 50, 100, 200, 400]
    by_count = {n: [] for n in names}
    by_length = {n: [] for n in names}
    for i in range(5):
        for kind, name in enumerate(names):
            by_count[name].append(measure(run_lines, fan(counts[i], 100), kind))
            by_length[name].append(measure(run_lines, fan(100000, lengths[i]), kind))
        progress((i + 1) * 16)
    rng = np.random.default_rng(2)
    circle_counts = [10000, 20000, 30000, 40000, 50000]
    circles = [measure(run_circles, rng.integers(1, 200, n)) for n in circle_counts]
    radii = [10, 50, 100, 200, 400]
    by_radius = [measure(run_circles, np.full(50000, r)) for r in radii]
    progress(100)
    return [
        ("Отрезки: время от количества (длина 100)", counts, by_count),
        ("Отрезки: время от длины (100 000 шт.)", lengths, by_length),
        ("Окружности: время от количества (R 1–199)", circle_counts, {"Брезенхем": circles}),
        ("Окружности: время от радиуса (50 000 шт.)", radii, {"Брезенхем": by_radius}),
    ]
