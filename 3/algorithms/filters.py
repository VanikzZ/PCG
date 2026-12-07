from image_buffer import ImageBuffer

def gaussian_kernel_1d(sigma):
    size = int(6 * sigma) | 1
    kernel = []
    total = 0
    for i in range(size):
        x = i - size // 2
        val = (1 / (2 * 3.1415 * sigma ** 2)) * (2.718 ** (-(x*x) / (2 * sigma ** 2)))
        kernel.append(val)
        total += val
    return [k / total for k in kernel]

def separable_gaussian(img: ImageBuffer, sigma=1.5) -> ImageBuffer:
    kernel = gaussian_kernel_1d(sigma)
    half = len(kernel) // 2
    w, h = img.width, img.height

    temp = ImageBuffer(w, h)
    
    for y in range(h):
        for x in range(w):
            acc = 0.0
            for k in range(len(kernel)):
                px = max(0, min(w - 1, x + k - half))
                acc += img.get_pixel(px, y) * kernel[k]
            temp.set_pixel(x, y, acc)

    out = ImageBuffer(w, h)
    for y in range(h):
        for x in range(w):
            acc = 0.0
            for k in range(len(kernel)):
                py = max(0, min(h - 1, y + k - half))
                acc += temp.get_pixel(x, py) * kernel[k]
            out.set_pixel(x, y, acc)
            
    return out