import math
from core.virtual_grid import VirtualGrid

class RasterEngine:
    @staticmethod
    def dda_line(grid: VirtualGrid, x1, y1, x2, y2):
        dx = x2 - x1
        dy = y2 - y1
        steps = max(abs(dx), abs(dy))
        if steps == 0:
            grid.set_pixel(x1, y1)
            return
        x_inc = dx / steps
        y_inc = dy / steps
        x, y = x1, y1
        for _ in range(int(steps) + 1):
            grid.set_pixel(x, y)
            x += x_inc
            y += y_inc

    @staticmethod
    def bresenham_line(grid: VirtualGrid, x1, y1, x2, y2):
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
        dx = abs(x2 - x1)
        dy = abs(y2 - y1)
        sx = 1 if x1 < x2 else -1
        sy = 1 if y1 < y2 else -1
        err = dx - dy
        
        w = grid.width
        h = grid.height
        matrix = grid.matrix
        
        while True:
            if 0 <= x1 < w and 0 <= y1 < h:
                matrix[y1, x1] = min(1.0, matrix[y1, x1] + 1.0)
                
            if x1 == x2 and y1 == y2:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x1 += sx
            if e2 < dx:
                err += dx
                y1 += sy

    @staticmethod
    def wu_line(grid: VirtualGrid, x1, y1, x2, y2):
        steep = abs(y2 - y1) > abs(x2 - x1)
        if steep:
            x1, y1 = y1, x1
            x2, y2 = y2, x2
        if x1 > x2:
            x1, x2 = x2, x1
            y1, y2 = y2, y1
            
        dx = x2 - x1
        dy = y2 - y1
        gradient = dy / dx if dx != 0 else 1.0

        xend = round(x1)
        yend = y1 + gradient * (xend - x1)
        xgap = 1 - ((x1 + 0.5) % 1)
        xpxl1 = int(xend)
        ypxl1 = int(math.floor(yend))
        
        if steep:
            grid.set_pixel(ypxl1, xpxl1, (1 - (yend % 1)) * xgap)
            grid.set_pixel(ypxl1 + 1, xpxl1, (yend % 1) * xgap)
        else:
            grid.set_pixel(xpxl1, ypxl1, (1 - (yend % 1)) * xgap)
            grid.set_pixel(xpxl1, ypxl1 + 1, (yend % 1) * xgap)
            
        intery = yend + gradient

        xend = round(x2)
        yend = y2 + gradient * (xend - x2)
        xgap = 1 - ((x2 + 0.5) % 1)
        xpxl2 = int(xend)
        ypxl2 = int(math.floor(yend))
        
        if steep:
            grid.set_pixel(ypxl2, xpxl2, (1 - (yend % 1)) * xgap)
            grid.set_pixel(ypxl2 + 1, xpxl2, (yend % 1) * xgap)
        else:
            grid.set_pixel(xpxl2, ypxl2, (1 - (yend % 1)) * xgap)
            grid.set_pixel(xpxl2, ypxl2 + 1, (yend % 1) * xgap)

        for x in range(xpxl1 + 1, xpxl2):
            if steep:
                grid.set_pixel(int(math.floor(intery)), x, 1 - (intery % 1))
                grid.set_pixel(int(math.floor(intery)) + 1, x, intery % 1)
            else:
                grid.set_pixel(x, int(math.floor(intery)), 1 - (intery % 1))
                grid.set_pixel(x, int(math.floor(intery)) + 1, intery % 1)
            intery += gradient

    @staticmethod
    def bresenham_circle(grid: VirtualGrid, xc, yc, r):
        x = 0
        y = r
        d = 3 - 2 * r
        while y >= x:
            grid.set_pixel(xc + x, yc + y)
            grid.set_pixel(xc - x, yc + y)
            grid.set_pixel(xc + x, yc - y)
            grid.set_pixel(xc - x, yc - y)
            grid.set_pixel(xc + y, yc + x)
            grid.set_pixel(xc - y, yc + x)
            grid.set_pixel(xc + y, yc - x)
            grid.set_pixel(xc - y, yc - x)
            x += 1
            if d > 0:
                y -= 1
                d = d + 4 * (x - y) + 10
            else:
                d = d + 4 * x + 6

    @staticmethod
    def castle_piteway(grid: VirtualGrid, x1, y1, x2, y2):
        pass