class ImageBuffer:
    def __init__(self, width, height, channels=3):
        self.width = width
        self.height = height
        self.channels = channels
        self.data = bytearray(width * height * channels)

    def get_pixel(self, x, y, c=0):
        x = max(0, min(x, self.width - 1))
        y = max(0, min(y, self.height - 1))
        idx = (y * self.width + x) * self.channels + c
        return self.data[idx]

    def set_pixel(self, x, y, val, c=0):
        idx = (y * self.width + x) * self.channels + c
        self.data[idx] = max(0, min(255, int(val)))

    def get_luminance(self, x, y):
        r = self.get_pixel(x, y, 0)
        g = self.get_pixel(x, y, 1)
        b = self.get_pixel(x, y, 2)
        return int(0.299 * r + 0.587 * g + 0.114 * b)

    def set_luminance(self, x, y, new_lum):
        r = self.get_pixel(x, y, 0)
        g = self.get_pixel(x, y, 1)
        b = self.get_pixel(x, y, 2)
        
        old_lum = 0.299 * r + 0.587 * g + 0.114 * b
        
        if old_lum == 0:
            self.set_pixel(x, y, new_lum, 0)
            self.set_pixel(x, y, new_lum, 1)
            self.set_pixel(x, y, new_lum, 2)
            return
            
        ratio = new_lum / old_lum
        
        self.set_pixel(x, y, r * ratio, 0)
        self.set_pixel(x, y, g * ratio, 1)
        self.set_pixel(x, y, b * ratio, 2)