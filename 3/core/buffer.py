import numpy as np
from numba import njit, prange

CLAMP, REFLECT = 0, 1


@njit
def index(i, n, mode):
    if 0 <= i < n:
        return i
    if mode == CLAMP:
        return 0 if i < 0 else n - 1
    i %= 2 * n
    return i if i < n else 2 * n - 1 - i


@njit(parallel=True)
def pad(src, ry, rx, mode):
    h, w = src.shape
    out = np.empty((h + 2 * ry, w + 2 * rx), np.float64)
    for y in prange(h + 2 * ry):
        sy = index(y - ry, h, mode)
        for x in range(w + 2 * rx):
            out[y, x] = src[sy, index(x - rx, w, mode)]
    return out


@njit(parallel=True)
def to_uint8(src):
    h, w = src.shape
    out = np.empty((h, w), np.uint8)
    for y in prange(h):
        for x in range(w):
            out[y, x] = int(min(255.0, max(0.0, src[y, x])) + 0.5)
    return out


@njit(parallel=True)
def grayscale(rgb):
    h, w = rgb.shape[0], rgb.shape[1]
    out = np.empty((h, w), np.uint8)
    for y in prange(h):
        for x in range(w):
            out[y, x] = int(0.299 * rgb[y, x, 0] + 0.587 * rgb[y, x, 1] + 0.114 * rgb[y, x, 2] + 0.5)
    return out


@njit
def histogram(channel):
    result = np.zeros(256, np.int64)
    h, w = channel.shape
    for y in range(h):
        for x in range(w):
            result[channel[y, x]] += 1
    return result


def per_channel(image, function):
    if image.ndim == 2:
        return function(image)
    return np.stack([function(image[:, :, c]) for c in range(3)], axis=2)
