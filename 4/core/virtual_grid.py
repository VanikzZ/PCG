import numpy as np

class VirtualGrid:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.matrix = np.zeros((height, width), dtype=np.float32)

    def clear(self):
        self.matrix.fill(0.0)

    def set_pixel(self, x, y, intensity=1.0):
        ix, iy = int(round(x)), int(round(y))
        if 0 <= ix < self.width and 0 <= iy < self.height:
            self.matrix[iy, ix] = min(1.0, self.matrix[iy, ix] + intensity)