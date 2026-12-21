import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import numpy as np

import bench
import engine

COLORS = ["#d62728", "#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e"]
CURVES = ["Окружность Брезенхема", "Эллипс Питвея"]


class VirtualGrid:
    def __init__(self, size=401):
        self.data = np.zeros((size, size))

    def clear(self):
        self.data[:] = 0


class GridPainter:
    def __init__(self, canvas, grid):
        self.canvas = canvas
        self.grid = grid
        self.cell = 20

    def paint(self):
        c, s = self.canvas, self.cell
        c.delete("all")
        w, h = max(c.winfo_width(), 200), max(c.winfo_height(), 200)
        ox, oy = w // 2, h // 2
        nx, ny = w // (2 * s) + 1, h // (2 * s) + 1
        middle = self.grid.data.shape[0] // 2
        for y in range(-min(ny, middle), min(ny, middle) + 1):
            for x in range(-min(nx, middle), min(nx, middle) + 1):
                value = self.grid.data[y + middle, x + middle]
                if value > 0:
                    shade = int(255 * (1 - value))
                    color = f"#{shade:02x}{shade:02x}{shade:02x}"
                    c.create_rectangle(ox + (x - 0.5) * s, oy - (y + 0.5) * s, ox + (x + 0.5) * s, oy - (y - 0.5) * s, fill=color, width=0)
        for x in range(-nx, nx + 1):
            c.create_line(ox + (x - 0.5) * s, 0, ox + (x - 0.5) * s, h, fill="#ddd")
        for y in range(-ny, ny + 1):
            c.create_line(0, oy - (y - 0.5) * s, w, oy - (y - 0.5) * s, fill="#ddd")
        c.create_line(0, oy, w, oy, fill="#c00", arrow="last")
        c.create_line(ox, h, ox, 0, fill="#c00", arrow="last")
        every = 1 if s >= 24 else 5 if s >= 8 else 20
        for x in range(-nx, nx + 1):
            if x % every == 0:
                c.create_text(ox + x * s, oy + 8, text=str(x), font=("Arial", 7), fill="#900")
        for y in range(-ny, ny + 1):
            if y % every == 0 and y:
                c.create_text(ox - 10, oy - y * s, text=str(y), font=("Arial", 7), fill="#900")
        c.create_text(w - 10, oy - 10, text="X", fill="#c00")
        c.create_text(ox + 10, 10, text="Y", fill="#c00")


class App:
    def __init__(self, window):
        self.window = window
        self.grid = VirtualGrid()
        self.messages = queue.Queue()
        window.title("Лабораторная 4: растровые алгоритмы")
        window.geometry("1100x700")
        tabs = ttk.Notebook(window)
        tabs.pack(fill="both", expand=True)
        draw = ttk.Frame(tabs)
        speed = ttk.Frame(tabs)
        tabs.add(draw, text="Растр")
        tabs.add(speed, text="Бенчмарк")
        panel = ttk.Frame(draw, padding=8)
        panel.pack(side="left", fill="y")
        self.method = ttk.Combobox(panel, values=list(engine.LINES) + CURVES, state="readonly", width=26)
        self.method.current(2)
        self.method.pack(fill="x")
        self.fields = {}
        for name, value in (("x0", 0), ("y0", 0), ("x1", 8), ("y1", 3), ("R или a", 8), ("b", 5)):
            row = ttk.Frame(panel)
            row.pack(fill="x", pady=1)
            ttk.Label(row, text=name, width=8).pack(side="left")
            self.fields[name] = tk.StringVar(value=str(value))
            ttk.Entry(row, textvariable=self.fields[name], width=10).pack(side="left")
        ttk.Button(panel, text="Растеризовать", command=self.rasterize).pack(fill="x", pady=4)
        ttk.Button(panel, text="Очистить", command=self.clear).pack(fill="x")
        ttk.Label(panel, text="Масштаб (или колесо мыши)").pack(anchor="w", pady=(8, 0))
        self.scale = ttk.Scale(panel, from_=4, to=50, value=20, command=self.zoom)
        self.scale.pack(fill="x")
        ttk.Label(panel, wraplength=210, text="Для кривых x0, y0 задают центр. Пиксель (x, y) — клетка с центром в целой точке (x, y), её границы x±0,5 и y±0,5.").pack(anchor="w", pady=8)
        canvas = tk.Canvas(draw, background="white")
        canvas.pack(side="left", fill="both", expand=True)
        self.painter = GridPainter(canvas, self.grid)
        canvas.bind("<Configure>", lambda e: self.painter.paint())
        canvas.bind("<MouseWheel>", lambda e: self.scale.set(self.scale.get() + (2 if e.delta > 0 else -2)))
        top = ttk.Frame(speed, padding=8)
        top.pack(fill="x")
        self.button = ttk.Button(top, text="Запустить стресс-тест", command=self.start)
        self.button.pack(side="left")
        self.bar = ttk.Progressbar(top, length=300)
        self.bar.pack(side="left", padx=8)
        self.plots = tk.Canvas(speed, background="white")
        self.plots.pack(fill="both", expand=True)

    def zoom(self, value):
        self.painter.cell = int(float(value))
        self.painter.paint()

    def clear(self):
        self.grid.clear()
        self.painter.paint()

    def rasterize(self):
        try:
            x0, y0, x1, y1, a, b = (int(v.get()) for v in self.fields.values())
            if max(map(abs, (x0, y0, x1, y1, a, b))) > 1000 or a < 1 or b < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Нужны целые числа до 1000 по модулю, R, a, b не меньше 1")
            return
        name = self.method.get()
        if name in engine.LINES:
            engine.LINES[name](self.grid.data, x0, y0, x1, y1)
        elif name == CURVES[0]:
            engine.bresenham_circle(self.grid.data, x0, y0, a)
        else:
            engine.pitteway_ellipse(self.grid.data, x0, y0, a, b)
        self.painter.paint()

    def start(self):
        self.button.state(["disabled"])
        threading.Thread(target=self.work, daemon=True).start()
        self.window.after(100, self.poll)

    def work(self):
        try:
            self.messages.put(bench.benchmark(self.messages.put))
        except Exception as error:
            self.messages.put(error)

    def poll(self):
        while not self.messages.empty():
            message = self.messages.get()
            if isinstance(message, int):
                self.bar["value"] = message
                continue
            self.button.state(["!disabled"])
            if isinstance(message, Exception):
                messagebox.showerror("Ошибка", str(message))
            else:
                self.plot(message)
            return
        self.window.after(100, self.poll)

    def plot(self, charts):
        c = self.plots
        c.delete("all")
        w, h = c.winfo_width() // 2, c.winfo_height() // 2
        for index, (title, xs, series) in enumerate(charts):
            left, top = index % 2 * w + 60, index // 2 * h + 30
            pw, ph = w - 215, h - 70
            peak = max(max(v) for v in series.values())
            c.create_text(left + pw / 2, top - 15, text=title)
            c.create_line(left, top, left, top + ph, left + pw, top + ph)
            c.create_text(left - 30, top, text=f"{peak:.0f} мс")
            c.create_text(left - 10, top + ph, text="0")
            for x in xs:
                c.create_text(left + pw * x / xs[-1], top + ph + 12, text=str(x), font=("Arial", 7))
            for number, (name, values) in enumerate(series.items()):
                points = [p for x, v in zip(xs, values) for p in (left + pw * x / xs[-1], top + ph - ph * v / peak)]
                c.create_line(*points, fill=COLORS[number], width=2)
                c.create_text(left + pw + 10, top + 16 * number + 8, anchor="w", fill=COLORS[number], text=f"{name}: {values[-1]:.0f}")


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
