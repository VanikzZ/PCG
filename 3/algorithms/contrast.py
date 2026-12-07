import colorsys
from image_buffer import ImageBuffer

def build_histogram(img: ImageBuffer):
    hist = [0] * 256
    for y in range(img.height):
        for x in range(img.width):
            r = img.get_pixel(x, y, 0) / 255.0
            g = img.get_pixel(x, y, 1) / 255.0
            b = img.get_pixel(x, y, 2) / 255.0
            _, _, v = colorsys.rgb_to_hsv(r, g, b)
            hist[int(v * 255)] += 1
    return hist

def equalize_histogram(img: ImageBuffer) -> ImageBuffer:
    hist = build_histogram(img)
    cdf = [0] * 256
    cdf[0] = hist[0]
    for i in range(1, 256):
        cdf[i] = cdf[i-1] + hist[i]
    
    total = img.width * img.height
    lut = [0] * 256
    cdf_min = next((c for c in cdf if c > 0), 0)
    denom = total - cdf_min
    
    if denom == 0:
        return img
    
    for i in range(256):
        lut[i] = int(((cdf[i] - cdf_min) / denom) * 255)

    out = ImageBuffer(img.width, img.height, 3)
    for y in range(img.height):
        for x in range(img.width):
            r = img.get_pixel(x, y, 0) / 255.0
            g = img.get_pixel(x, y, 1) / 255.0
            b = img.get_pixel(x, y, 2) / 255.0
            
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            new_v = lut[int(v * 255)] / 255.0
            
            nr, ng, nb = colorsys.hsv_to_rgb(h, s, new_v)
            
            out.set_pixel(x, y, nr * 255, 0)
            out.set_pixel(x, y, ng * 255, 1)
            out.set_pixel(x, y, nb * 255, 2)
    return out

def clahe(img: ImageBuffer, tile_size=8, clip_limit=2.0) -> ImageBuffer:
    w, h = img.width, img.height
    out = ImageBuffer(w, h, 3)
    tw, th = max(1, w // tile_size), max(1, h // tile_size)
    
    luts = []
    for ty in range(tile_size):
        for tx in range(tile_size):
            hist = [0] * 256
            for y in range(ty*th, min((ty+1)*th, h)):
                for x in range(tx*tw, min((tx+1)*tw, w)):
                    r = img.get_pixel(x, y, 0) / 255.0
                    g = img.get_pixel(x, y, 1) / 255.0
                    b = img.get_pixel(x, y, 2) / 255.0
                    _, _, v = colorsys.rgb_to_hsv(r, g, b)
                    hist[int(v * 255)] += 1
            
            limit = max(1, int(clip_limit * (tw * th) / 256))
            excess = sum(max(0, h_val - limit) for h_val in hist)
            hist = [min(h_val, limit) for h_val in hist]
            hist = [h_val + excess // 256 for h_val in hist]
            
            cdf = [0]*256
            cdf[0] = hist[0]
            for i in range(1, 256):
                cdf[i] = cdf[i-1] + hist[i]
            
            total = tw * th
            lut = [int((cdf[i] / total) * 255) for i in range(256)]
            luts.append(lut)

    for y in range(h):
        ty = min(y // th, tile_size - 1)
        for x in range(w):
            tx = min(x // tw, tile_size - 1)
            lut = luts[ty * tile_size + tx]
            
            r = img.get_pixel(x, y, 0) / 255.0
            g = img.get_pixel(x, y, 1) / 255.0
            b = img.get_pixel(x, y, 2) / 255.0
            
            h_val, s, v = colorsys.rgb_to_hsv(r, g, b)
            new_v = lut[int(v * 255)] / 255.0
            
            nr, ng, nb = colorsys.hsv_to_rgb(h_val, s, new_v)
            
            out.set_pixel(x, y, nr * 255, 0)
            out.set_pixel(x, y, ng * 255, 1)
            out.set_pixel(x, y, nb * 255, 2)
            
    return out