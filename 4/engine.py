import numpy as np
from numba import njit


@njit
def set_pixel(grid, x, y, intensity):
    row = y + grid.shape[0] // 2
    col = x + grid.shape[1] // 2
    if 0 <= row < grid.shape[0] and 0 <= col < grid.shape[1]:
        if intensity > grid[row, col]:
            grid[row, col] = intensity


@njit
def step_line(grid, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    if dx == 0 and dy == 0:
        set_pixel(grid, x0, y0, 1.0)
    elif abs(dx) >= abs(dy):
        k = dy / dx
        b = y0 - k * x0
        s = 1 if dx > 0 else -1
        for x in range(x0, x1 + s, s):
            set_pixel(grid, x, int(np.floor(k * x + b + 0.5)), 1.0)
    else:
        k = dx / dy
        b = x0 - k * y0
        s = 1 if dy > 0 else -1
        for y in range(y0, y1 + s, s):
            set_pixel(grid, int(np.floor(k * y + b + 0.5)), y, 1.0)


@njit
def dda_line(grid, x0, y0, x1, y1):
    n = max(abs(x1 - x0), abs(y1 - y0))
    xi = (x1 - x0) / max(n, 1)
    yi = (y1 - y0) / max(n, 1)
    x, y = float(x0), float(y0)
    for i in range(n + 1):
        set_pixel(grid, int(np.floor(x + 0.5)), int(np.floor(y + 0.5)), 1.0)
        x += xi
        y += yi


@njit
def bresenham_line(grid, x0, y0, x1, y1):
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    error = dx + dy
    while True:
        set_pixel(grid, x0, y0, 1.0)
        if x0 == x1 and y0 == y1:
            break
        doubled = 2 * error
        if doubled >= dy:
            error += dy
            x0 += sx
        if doubled <= dx:
            error += dx
            y0 += sy


@njit
def wu_line(grid, x0, y0, x1, y1):
    steep = abs(y1 - y0) > abs(x1 - x0)
    if steep:
        x0, y0, x1, y1 = y0, x0, y1, x1
    if x0 > x1:
        x0, y0, x1, y1 = x1, y1, x0, y0
    k = (y1 - y0) / (x1 - x0) if x1 != x0 else 0.0
    for x in range(x0, x1 + 1):
        y = y0 + k * (x - x0)
        base = int(np.floor(y + 1e-9))
        part = max(y - base, 0.0)
        for offset, alpha in ((0, 1.0 - part), (1, part)):
            if alpha > 1e-6:
                if steep:
                    set_pixel(grid, base + offset, x, alpha)
                else:
                    set_pixel(grid, x, base + offset, alpha)


@njit
def castle_pitteway_steps(a, b):
    steps = np.zeros(a, np.uint8)
    if b == 0:
        return steps
    if a == b:
        steps[:] = 1
        return steps
    x, y = a - b, b
    first = np.zeros(1, np.uint8)
    second = np.ones(1, np.uint8)
    while x != y:
        if x > y:
            x -= y
            second = np.concatenate((first, second[::-1]))
        else:
            y -= x
            first = np.concatenate((second, first[::-1]))
    unit = np.concatenate((second, first[::-1]))
    for i in range(a):
        steps[i] = unit[i % unit.size]
    return steps


@njit
def castle_pitteway_line(grid, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    sx = 1 if dx >= 0 else -1
    sy = 1 if dy >= 0 else -1
    a, b = abs(dx), abs(dy)
    steep = b > a
    if steep:
        a, b = b, a
    set_pixel(grid, x0, y0, 1.0)
    for diagonal in castle_pitteway_steps(a, b):
        if diagonal or not steep:
            x0 += sx
        if diagonal or steep:
            y0 += sy
        set_pixel(grid, x0, y0, 1.0)


@njit
def bresenham_circle(grid, cx, cy, r):
    x, y = 0, r
    d = 3 - 2 * r
    while x <= y:
        for px, py in ((x, y), (y, x)):
            set_pixel(grid, cx + px, cy + py, 1.0)
            set_pixel(grid, cx - px, cy + py, 1.0)
            set_pixel(grid, cx + px, cy - py, 1.0)
            set_pixel(grid, cx - px, cy - py, 1.0)
        if d < 0:
            d += 4 * x + 6
        else:
            d += 4 * (x - y) + 10
            y -= 1
        x += 1


@njit
def plot4(grid, cx, cy, x, y):
    set_pixel(grid, cx + x, cy + y, 1.0)
    set_pixel(grid, cx - x, cy + y, 1.0)
    set_pixel(grid, cx + x, cy - y, 1.0)
    set_pixel(grid, cx - x, cy - y, 1.0)


@njit
def pitteway_ellipse(grid, cx, cy, a, b):
    aa, bb = a * a, b * b
    x, y = 0, b
    dx, dy = 0, 2 * aa * b
    d = 4 * bb - 4 * aa * b + aa
    while dx < dy:
        plot4(grid, cx, cy, x, y)
        x += 1
        dx += 2 * bb
        if d < 0:
            d += 4 * (dx + bb)
        else:
            y -= 1
            dy -= 2 * aa
            d += 4 * (dx - dy + bb)
    d = bb * (2 * x + 1) ** 2 + 4 * aa * (y - 1) ** 2 - 4 * aa * bb
    while y >= 0:
        plot4(grid, cx, cy, x, y)
        y -= 1
        dy -= 2 * aa
        if d > 0:
            d += 4 * (aa - dy)
        else:
            x += 1
            dx += 2 * bb
            d += 4 * (dx - dy + aa)


LINES = {
    "Пошаговый": step_line,
    "ЦДА": dda_line,
    "Брезенхем": bresenham_line,
    "Ву": wu_line,
    "Кастл-Питвей": castle_pitteway_line,
}
