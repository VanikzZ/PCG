import numpy as np
from numba import njit, prange

from .buffer import pad, to_uint8

LAPLACE4 = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], np.float64)
LAPLACE8 = np.array([[1, 1, 1], [1, -8, 1], [1, 1, 1]], np.float64)


@njit(parallel=True)
def convolve(padded, kernel):
    kh, kw = kernel.shape
    h, w = padded.shape[0] - kh + 1, padded.shape[1] - kw + 1
    out = np.empty((h, w), np.float64)
    for y in prange(h):
        for x in range(w):
            total = 0.0
            for i in range(kh):
                for j in range(kw):
                    total += padded[y + i, x + j] * kernel[i, j]
            out[y, x] = total
    return out


def gaussian_kernel(radius, sigma):
    kernel = np.empty(2 * radius + 1)
    for i in range(2 * radius + 1):
        kernel[i] = np.exp(-((i - radius) ** 2) / (2 * sigma ** 2))
    return kernel / kernel.sum()


def gaussian_blur(channel, radius, sigma, mode):
    kernel = gaussian_kernel(radius, sigma)
    rows = convolve(pad(channel, 0, radius, mode), kernel.reshape(1, -1))
    return convolve(pad(rows, radius, 0, mode), kernel.reshape(-1, 1))


@njit(parallel=True)
def add_scaled_difference(base, a, b, k):
    h, w = base.shape
    out = np.empty((h, w), np.float64)
    for y in prange(h):
        for x in range(w):
            out[y, x] = base[y, x] + k * (a[y, x] - b[y, x])
    return out


def laplacian_sharpen(channel, kernel, strength, mode):
    response = convolve(pad(channel, 1, 1, mode), kernel)
    zero = np.zeros_like(response)
    return to_uint8(add_scaled_difference(channel.astype(np.float64), zero, response, strength))


def unsharp_mask(channel, radius, sigma, strength, mode):
    source = channel.astype(np.float64)
    blurred = gaussian_blur(channel, radius, sigma, mode)
    return to_uint8(add_scaled_difference(source, source, blurred, strength))


def high_pass(channel, kernel, mode):
    response = convolve(pad(channel, 1, 1, mode), kernel)
    return to_uint8(add_scaled_difference(np.full(response.shape, 128.0), response, np.zeros_like(response), 0.5))
