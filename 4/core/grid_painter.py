from PIL import Image, ImageTk

class GridPainter:
    @staticmethod
    def render_to_photo(grid, scale=2):
        img = Image.new("RGB", (grid.width * scale, grid.height * scale), "white")
        pixels = img.load()
        
        for y in range(grid.height):
            for x in range(grid.width):
                intensity = grid.matrix[y, x]
                if intensity > 0:
                    val = int(255 * (1.0 - intensity))
                    color = (val, val, val)
                    for dy in range(scale):
                        for dx in range(scale):
                            pixels[x * scale + dx, y * scale + dy] = color
        return ImageTk.PhotoImage(img)