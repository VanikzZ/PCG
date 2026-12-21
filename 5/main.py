import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np
from numba import njit
from PIL import Image, ImageTk

import clip
import polygon
from tree import Quadtree, bounds, query

W, H = 900, 700
POLY_MODE = "Многоугольники (Уайлер-Атертон)"


@njit
def draw(image, data, scale, ox, oy, r, g, b):
    height, width = image.shape[0], image.shape[1]
    for i in range(data.shape[0]):
        x = int(round(ox + data[i, 0] * scale))
        y = int(round(oy - data[i, 1] * scale))
        x1 = int(round(ox + data[i, 2] * scale))
        y1 = int(round(oy - data[i, 3] * scale))
        dx, dy = abs(x1 - x), -abs(y1 - y)
        sx, sy = 1 if x < x1 else -1, 1 if y < y1 else -1
        error = dx + dy
        while True:
            if 0 <= x < width and 0 <= y < height:
                image[y, x, 0], image[y, x, 1], image[y, x, 2] = r, g, b
            if x == x1 and y == y1:
                break
            e = 2 * error
            if e >= dy:
                error += dy
                x += sx
            if e <= dx:
                error += dx
                y += sy


def outline(contours):
    lines = [(*c[i], *c[(i + 1) % len(c)]) for c in contours for i in range(len(c))]
    return np.array(lines, float).reshape(-1, 4)


class App:
    def __init__(self, root):
        root.title("Лабораторная 5, вариант 18: отсечение")
        panel = ttk.Frame(root, padding=8)
        panel.pack(side="left", fill="y")
        self.mode = ttk.Combobox(panel, values=clip.ALGORITHMS + [POLY_MODE], state="readonly", width=32)
        self.mode.current(0)
        self.mode.pack(fill="x")
        self.mode.bind("<<ComboboxSelected>>", lambda e: self.redraw())
        for text, command in (("Открыть отрезки...", self.open_segments), ("Открыть многоугольники...", self.open_polygons), ("500 000 отрезков", self.generate)):
            ttk.Button(panel, text=text, command=command).pack(fill="x", pady=2)
        self.info = ttk.Label(panel, wraplength=220)
        self.info.pack(anchor="w", pady=8)
        ttk.Label(panel, wraplength=220, text="Мышь: тяните окно, отсекатель или конец отрезка. Колесо: размер окна и отсекателя. Зелёное: видимая часть, красное: отсекатель, серое и синее: исходные данные.").pack(anchor="w")
        self.canvas = tk.Canvas(root, width=W, height=H)
        self.canvas.pack(side="left")
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<MouseWheel>", lambda e: self.resize(1.1 if e.delta > 0 else 0.9))
        self.canvas.bind("<Button-4>", lambda e: self.resize(1.1))
        self.canvas.bind("<Button-5>", lambda e: self.resize(0.9))
        self.window = np.array([-40.0, -30.0, 40.0, 30.0])
        self.clipper = np.array([(-50, -20), (0, -50), (55, -10), (30, 45), (-35, 35)], float)
        self.subject = [[(-70, -40), (70, -40), (70, 60), (30, 60), (30, 0), (-30, 0), (-30, 60), (-70, 60)], [(-55, -30), (-55, -10), (55, -10), (55, -30)]]
        rng = np.random.default_rng(18)
        start = rng.uniform(-90, 90, (20, 2))
        self.set_data(np.hstack((start, start + rng.uniform(-60, 60, (20, 2)))))

    def set_data(self, data):
        self.data = data
        self.tree = Quadtree(data, 7 if len(data) > 10000 else 3)
        self.output = np.empty_like(data)
        self.fit()

    def fit(self):
        points = np.vstack((self.data.reshape(-1, 2), self.clipper, self.window.reshape(2, 2)))
        low, high = points.min(0), points.max(0)
        self.scale = min((W - 60) / max(high[0] - low[0], 1), (H - 60) / max(high[1] - low[1], 1))
        center = (low + high) / 2
        self.ox, self.oy = W / 2 - center[0] * self.scale, H / 2 + center[1] * self.scale
        self.background = None
        self.redraw()

    def open_segments(self):
        path = filedialog.askopenfilename(filetypes=[("Текст", "*.txt")])
        if not path:
            return
        try:
            values = open(path, encoding="utf-8").read().split()
            n = int(values[0])
            numbers = np.array(values[1:], float)
            if n < 1 or len(numbers) != 4 * n + 4 or not np.isfinite(numbers).all():
                raise ValueError("неверное количество чисел")
        except (ValueError, IndexError, OSError) as error:
            messagebox.showerror("Ошибка файла", str(error))
            return
        a, b = numbers[-4:-2], numbers[-2:]
        self.window = np.concatenate((np.minimum(a, b), np.maximum(a, b)))
        if self.mode.get() == POLY_MODE:
            self.mode.current(0)
        self.set_data(numbers[:-4].reshape(n, 4))

    def open_polygons(self):
        path = filedialog.askopenfilename(filetypes=[("Текст", "*.txt")])
        if not path:
            return
        try:
            subject, clipper = [], []
            for line in open(path, encoding="utf-8"):
                if line.strip():
                    kind, *values = line.split()
                    points = np.array(values, float).reshape(-1, 2)
                    if len(points) < 3 or kind not in ("S", "C"):
                        raise ValueError("строка: S или C и минимум 3 точки")
                    (subject if kind == "S" else clipper).append(points)
            if not subject or len(clipper) != 1:
                raise ValueError("нужны контуры S и ровно один контур C")
        except (ValueError, OSError) as error:
            messagebox.showerror("Ошибка файла", str(error))
            return
        self.subject, self.clipper = subject, clipper[0]
        self.mode.set(POLY_MODE)
        self.fit()

    def generate(self):
        rng = np.random.default_rng(1)
        start = rng.uniform(-500, 500, (500000, 2))
        self.window = np.array([-80.0, -60.0, 80.0, 60.0])
        self.mode.current(0)
        self.set_data(np.hstack((start, start + rng.uniform(-4, 4, (500000, 2)))))

    def redraw(self):
        kind = self.mode.current()
        polygons = self.mode.get() == POLY_MODE
        key = (polygons, self.scale)
        if self.background is None or self.key != key:
            self.key = key
            self.background = np.full((H, W, 3), 255, np.uint8)
            axes = np.array([(-self.ox, 0, W - self.ox, 0), (0, self.oy - H, 0, self.oy)]) / self.scale
            draw(self.background, axes, self.scale, self.ox, self.oy, 0, 0, 0)
            if not polygons:
                draw(self.background, self.data, self.scale, self.ox, self.oy, 170, 170, 190)
        image = self.background.copy()
        if kind < 3:
            x0, y0, x1, y1 = self.window
            shape = [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
        else:
            shape = [self.clipper]
        if polygons:
            draw(image, outline(self.subject), self.scale, self.ox, self.oy, 30, 80, 220)
        draw(image, outline(shape), self.scale, self.ox, self.oy, 220, 0, 0)
        start = time.perf_counter()
        try:
            if polygons:
                result = polygon.intersect(self.subject, shape)
                visible = outline(result) if result else np.empty((0, 4))
                text = f"Контуров результата: {len(result)}"
            else:
                poly = clip.convex_ccw(self.clipper) if kind == 3 else self.clipper
                area = bounds(poly) if kind == 3 else self.window
                t = self.tree
                count, ops = query(t.data, t.boxes, t.ranges, t.children, area, poly, kind, self.output)
                visible = self.output[:count]
                text = f"Отрезков: {len(self.data)}\nВидимых: {count}\nУмножений/делений: {ops}"
        except ValueError as error:
            visible, text = np.empty((0, 4)), str(error)
        elapsed = (time.perf_counter() - start) * 1000
        draw(image, visible, self.scale, self.ox, self.oy, 0, 160, 0)
        self.photo = ImageTk.PhotoImage(Image.fromarray(image))
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
        step = 10.0 ** np.floor(np.log10(W / self.scale / 8))
        step *= 5 if W / self.scale / step > 40 else 2 if W / self.scale / step > 16 else 1
        for value in np.arange(np.ceil(-self.ox / self.scale / step), (W - self.ox) / self.scale / step) * step:
            self.canvas.create_text(self.ox + value * self.scale, self.oy + 9, text=f"{value:g}")
        for value in np.arange(np.ceil((self.oy - H) / self.scale / step), self.oy / self.scale / step) * step:
            if value:
                self.canvas.create_text(self.ox - 16, self.oy - value * self.scale, text=f"{value:g}")
        total = (time.perf_counter() - start) * 1000
        self.info["text"] = f"{text}\nОтсечение: {elapsed:.2f} мс\nОтсечение и вывод: {total:.1f} мс"

    def world(self, event):
        return np.array(((event.x - self.ox) / self.scale, (self.oy - event.y) / self.scale))

    def press(self, event):
        self.last = self.world(event)
        self.grabbed = None
        if self.mode.current() < 4 and len(self.data) <= 1000:
            ends = self.data.reshape(-1, 2)
            distance = np.linalg.norm(ends - self.last, axis=1)
            if distance.min() * self.scale < 8:
                self.grabbed = int(distance.argmin())

    def drag(self, event):
        point = self.world(event)
        shift = point - self.last
        self.last = point
        if self.grabbed is not None:
            self.data.reshape(-1, 2)[self.grabbed] = point
            self.tree = Quadtree(self.data, 3)
            self.background = None
        elif self.mode.current() < 3:
            self.window += np.tile(shift, 2)
        else:
            self.clipper += shift
        self.redraw()

    def resize(self, factor):
        if self.mode.current() < 3:
            center = (self.window[:2] + self.window[2:]) / 2
            self.window = np.tile(center, 2) + (self.window - np.tile(center, 2)) * factor
        else:
            center = self.clipper.mean(0)
            self.clipper = center + (self.clipper - center) * factor
        self.redraw()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
