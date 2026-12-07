from image_buffer import ImageBuffer

def get_structuring_element(shape="square", size=3):
    se = []
    center = size // 2
    for y in range(size):
        row = []
        for x in range(size):
            if shape == "square":
                row.append(1)
            elif shape == "cross":
                row.append(1 if x == center or y == center else 0)
        se.append(row)
    return se

# Вспомогательная функция для быстрого доступа к памяти без проверок
def _get_fast(data, idx, default):
    if idx < 0 or idx >= len(data):
        return default
    return data[idx]

def dilate(img: ImageBuffer, se) -> ImageBuffer:
    w, h = img.width, img.height
    size = len(se)
    center = size // 2
    ch = img.channels
    out = ImageBuffer(w, h, ch)
    
    # Переводим в локальные переменные для скорости
    src = img.data
    dst = out.data
    stride = w * ch
    
    for y in range(h):
        for x in range(w):
            for c in range(ch):
                max_val = 0
                for ky in range(size):
                    py = y + ky - center
                    if py < 0 or py >= h:
                        continue
                    for kx in range(size):
                        if se[ky][kx]:
                            px = x + kx - center
                            if px < 0 or px >= w:
                                continue
                            idx = py * stride + px * ch + c
                            val = src[idx]
                            if val > max_val:
                                max_val = val
                dst[y * stride + x * ch + c] = max_val
    return out

def erode(img: ImageBuffer, se) -> ImageBuffer:
    w, h = img.width, img.height
    size = len(se)
    center = size // 2
    ch = img.channels
    out = ImageBuffer(w, h, ch)
    
    src = img.data
    dst = out.data
    stride = w * ch
    
    for y in range(h):
        for x in range(w):
            for c in range(ch):
                min_val = 255
                for ky in range(size):
                    py = y + ky - center
                    if py < 0 or py >= h:
                        continue
                    for kx in range(size):
                        if se[ky][kx]:
                            px = x + kx - center
                            if px < 0 or px >= w:
                                continue
                            idx = py * stride + px * ch + c
                            val = src[idx]
                            if val < min_val:
                                min_val = val
                dst[y * stride + x * ch + c] = min_val
    return out

def morphological_gradient(img: ImageBuffer, se) -> ImageBuffer:
    dil = dilate(img, se)
    ero = erode(img, se)
    out = ImageBuffer(img.width, img.height, img.channels)
    
    # Быстрый цикл без вызовов функций
    for i in range(len(dil.data)):
        v = dil.data[i] - ero.data[i]
        out.data[i] = 255 if v > 255 else (0 if v < 0 else v)
    return out