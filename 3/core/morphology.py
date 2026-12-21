import numpy as np
from numba import njit, prange

from .buffer import pad


def structuring_element(shape, height, width):
    element = np.zeros((height, width), np.uint8)
    cy, cx = height // 2, width // 2
    for y in range(height):
        for x in range(width):
            if shape == "Прямоугольник":
                inside = True
            elif shape == "Крест":
                inside = y == cy or x == cx
            elif shape == "Эллипс":
                inside = ((y - cy) / max(cy, 0.5)) ** 2 + ((x - cx) / max(cx, 0.5)) ** 2 <= 1.0
            else:
                inside = abs((y - cy) / max(cy, 1)) + abs((x - cx) / max(cx, 1)) <= 1.0
            element[y, x] = inside
    return element


@njit(parallel=True)
def extremum(padded, dy, dx, ry, rx, maximum):
    h, w = padded.shape[0] - 2 * ry, padded.shape[1] - 2 * rx
    out = np.empty((h, w), np.uint8)
    for y in prange(h):
        for x in range(w):
            best = 0.0 if maximum else 255.0
            for k in range(dy.size):
                value = padded[y + ry + dy[k], x + rx + dx[k]]
                if (maximum and value > best) or (not maximum and value < best):
                    best = value
            out[y, x] = int(best)
    return out


def apply(channel, element, mode, maximum):
    cy, cx = element.shape[0] // 2, element.shape[1] // 2
    dy, dx = np.nonzero(element)
    dy, dx = dy - cy, dx - cx
    if maximum:
        dy, dx = -dy, -dx
    ry, rx = element.shape[0] // 2, element.shape[1] // 2
    return extremum(pad(channel, ry, rx, mode), dy, dx, ry, rx, maximum)


@njit(parallel=True)
def subtract(a, b):
    h, w = a.shape
    out = np.empty((h, w), np.uint8)
    for y in prange(h):
        for x in range(w):
            out[y, x] = max(int(a[y, x]) - int(b[y, x]), 0)
    return out


def erode(channel, element, mode):
    return apply(channel, element, mode, False)


def dilate(channel, element, mode):
    return apply(channel, element, mode, True)


def opening(channel, element, mode):
    return dilate(erode(channel, element, mode), element, mode)


def closing(channel, element, mode):
    return erode(dilate(channel, element, mode), element, mode)


def gradient(channel, element, mode):
    return subtract(dilate(channel, element, mode), erode(channel, element, mode))


def top_hat(channel, element, mode):
    return subtract(channel, opening(channel, element, mode))


def black_hat(channel, element, mode):
    return subtract(closing(channel, element, mode), channel)


OPERATIONS = {
    "Эрозия": erode,
    "Дилатация": dilate,
    "Размыкание": opening,
    "Замыкание": closing,
    "Морфологический градиент": gradient,
    "Top-Hat": top_hat,
    "Black-Hat": black_hat,
}
