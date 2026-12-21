import numpy as np
from numba import njit

from clip import EPS, clip_many


class Quadtree:
    def __init__(self, data, depth=6):
        side = 1 << depth
        low = np.minimum(data[:, :2], data[:, 2:])
        high = np.maximum(data[:, :2], data[:, 2:])
        center = (low + high) / 2
        origin = center.min(0)
        size = max((center.max(0) - origin).max(), 1.0)
        cell = np.clip(((center - origin) / size * side).astype(np.int64), 0, side - 1)
        code = np.zeros(len(data), np.int64)
        for bit in range(depth):
            code |= ((cell[:, 0] >> bit) & 1) << (2 * bit)
            code |= ((cell[:, 1] >> bit) & 1) << (2 * bit + 1)
        order = np.argsort(code, kind="stable")
        code = code[order]
        self.data = data[order]
        low, high = low[order], high[order]
        boxes, ranges, children = [], [], []

        def build(start, end, level, prefix):
            node = len(boxes)
            boxes.append(np.concatenate((low[start:end].min(0), high[start:end].max(0))))
            ranges.append((start, end))
            children.append([-1, -1, -1, -1])
            if level < depth and end - start > 16:
                width = 1 << (2 * (depth - level - 1))
                marks = np.searchsorted(code[start:end], [prefix + k * width for k in range(5)]) + start
                for k in range(4):
                    if marks[k + 1] > marks[k]:
                        children[node][k] = build(marks[k], marks[k + 1], level + 1, prefix + k * width)
            return node

        build(0, len(data), 0, 0)
        self.boxes = np.array(boxes)
        self.ranges = np.array(ranges, np.int64)
        self.children = np.array(children, np.int64)


@njit
def query(data, boxes, ranges, children, w, poly, kind, out):
    count, ops = 0, 0
    stack = [0]
    while len(stack) > 0:
        node = stack.pop()
        b = boxes[node]
        if b[2] < w[0] - EPS or b[0] > w[2] + EPS or b[3] < w[1] - EPS or b[1] > w[3] + EPS:
            continue
        start, end = ranges[node, 0], ranges[node, 1]
        if kind < 3 and b[0] >= w[0] and b[1] >= w[1] and b[2] <= w[2] and b[3] <= w[3]:
            for i in range(start, end):
                out[count] = data[i]
                count += 1
            continue
        leaf = True
        for child in children[node]:
            if child >= 0:
                leaf = False
                stack.append(child)
        if leaf:
            count, more = clip_many(data, np.arange(start, end), w, poly, kind, out, count)
            ops += more
    return count, ops


def bounds(poly):
    return np.concatenate((poly.min(0), poly.max(0)))
