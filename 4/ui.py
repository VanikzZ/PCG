import tkinter as tk
import time
from core.virtual_grid import VirtualGrid
from core.raster_engine import RasterEngine
from core.grid_painter import GridPainter

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Лабораторная 4 - Растровые алгоритмы")
        self.geometry("1100x800")
        
        self.grid = VirtualGrid(400, 400)
        self.scale = 2
        
        # --- Панель управления ---
        top = tk.Frame(self)
        top.pack(fill=tk.X, pady=5)
        
        # Поля ввода для координат
        tk.Label(top, text="X1:").pack(side=tk.LEFT)
        self.ent_x1 = tk.Entry(top, width=5)
        self.ent_x1.insert(0, "50")
        self.ent_x1.pack(side=tk.LEFT, padx=2)

        tk.Label(top, text="Y1:").pack(side=tk.LEFT)
        self.ent_y1 = tk.Entry(top, width=5)
        self.ent_y1.insert(0, "50")
        self.ent_y1.pack(side=tk.LEFT, padx=2)

        tk.Label(top, text="X2:").pack(side=tk.LEFT)
        self.ent_x2 = tk.Entry(top, width=5)
        self.ent_x2.insert(0, "350")
        self.ent_x2.pack(side=tk.LEFT, padx=2)

        tk.Label(top, text="Y2:").pack(side=tk.LEFT)
        self.ent_y2 = tk.Entry(top, width=5)
        self.ent_y2.insert(0, "350")
        self.ent_y2.pack(side=tk.LEFT, padx=2)
        
        # Кнопки алгоритмов
        tk.Button(top, text="ЦДА", command=self.run_dda).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Брезенхем", command=self.run_bres).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Ву", command=self.run_wu).pack(side=tk.LEFT, padx=5)
        
        # Отдельная строка для окружности
        mid = tk.Frame(self)
        mid.pack(fill=tk.X, pady=5)
        tk.Label(mid, text="R:").pack(side=tk.LEFT)
        self.ent_r = tk.Entry(mid, width=5)
        self.ent_r.insert(0, "100")
        self.ent_r.pack(side=tk.LEFT, padx=2)
        tk.Button(mid, text="Окружность", command=self.run_circle).pack(side=tk.LEFT, padx=5)
        
        # Очистка и Бенчмарк
        tk.Button(mid, text="Очистить", command=self.clear_canvas).pack(side=tk.LEFT, padx=15)
        tk.Button(mid, text="БЕНЧМАРК", command=self.run_benchmark, bg="orange").pack(side=tk.RIGHT, padx=5)
        
        # Холст
        self.canvas = tk.Label(self, bg="gray")
        self.canvas.pack(expand=True)
        
        self.draw_grid()

    def get_coords(self):
        try:
            x1 = int(self.ent_x1.get())
            y1 = int(self.ent_y1.get())
            x2 = int(self.ent_x2.get())
            y2 = int(self.ent_y2.get())
            return x1, y1, x2, y2
        except ValueError:
            return 50, 50, 350, 350

    def draw_grid(self):
        photo = GridPainter.render_to_photo(self.grid, self.scale)
        self.canvas.config(image=photo, text="")
        self.canvas.image = photo

    def run_dda(self):
        self.grid.clear()
        x1, y1, x2, y2 = self.get_coords()
        RasterEngine.dda_line(self.grid, x1, y1, x2, y2)
        self.draw_grid()

    def run_bres(self):
        self.grid.clear()
        x1, y1, x2, y2 = self.get_coords()
        RasterEngine.bresenham_line(self.grid, x1, y1, x2, y2)
        self.draw_grid()

    def run_wu(self):
        self.grid.clear()
        x1, y1, x2, y2 = self.get_coords()
        RasterEngine.wu_line(self.grid, x1, y1, x2, y2)
        self.draw_grid()

    def run_circle(self):
        self.grid.clear()
        try:
            r = int(self.ent_r.get())
        except ValueError:
            r = 100
        RasterEngine.bresenham_circle(self.grid, 200, 200, r)
        self.draw_grid()

    def clear_canvas(self):
        self.grid.clear()
        self.draw_grid()

    def run_benchmark(self):
        self.grid.clear()
        start = time.perf_counter()
        for _ in range(5000):
            RasterEngine.dda_line(self.grid, 10, 10, 390, 390)
        dda_time = time.perf_counter() - start
        
        self.grid.clear()
        start = time.perf_counter()
        for _ in range(5000):
            RasterEngine.bresenham_line(self.grid, 10, 10, 390, 390)
        bres_time = time.perf_counter() - start
        
        print(f"--- БЕНЧМАРК ---")
        print(f"ЦДА (5000 линий): {dda_time:.4f} сек")
        print(f"Брезенхем (5000 линий): {bres_time:.4f} сек")
        print(f"Брезенхем быстрее в {dda_time / bres_time:.2f} раз")
        
        self.grid.clear()
        self.canvas.config(text=f"ЦДА: {dda_time:.4f}s\nБрезенхем: {bres_time:.4f}s", 
                           image="", font=("Arial", 20))