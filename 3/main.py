import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import numpy as np
from PIL import Image, ImageTk

from core import buffer, filters, morphology

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
SHARPEN = ["Лапласиан 4", "Лапласиан 8", "Нерезкое маскирование", "Отклик ВЧ-фильтра"]
SHAPES = ["Прямоугольник", "Крест", "Эллипс", "Ромб", "Свой"]


class App:
    def __init__(self, window):
        self.window = window
        self.source = None
        self.result = None
        self.photos = {}
        self.results = queue.Queue()
        window.title("Лабораторная 3, вариант 18")
        panel = ttk.Frame(window, padding=8)
        panel.pack(side="left", fill="y")
        ttk.Button(panel, text="Открыть...", command=self.open_file).pack(fill="x")
        ttk.Button(panel, text="Тестовые картинки...", command=self.open_sample).pack(fill="x")
        self.gray = tk.BooleanVar()
        ttk.Checkbutton(panel, text="В оттенках серого", variable=self.gray, command=self.show_source).pack(anchor="w")
        self.border = self.combo(panel, "Края", ["Reflect", "Clamp"])
        self.method = self.combo(panel, "Метод", SHARPEN + list(morphology.OPERATIONS))
        self.radius = self.number(panel, "Радиус (маскирование)", 1, 15, 1, 3)
        self.sigma = self.number(panel, "Сигма (маскирование)", 0.3, 8, 0.1, 1.5)
        self.strength = self.number(panel, "Сила (резкость)", 0.1, 5, 0.1, 1.0)
        self.shape = self.combo(panel, "Структурирующий элемент", SHAPES)
        self.height = self.number(panel, "Высота элемента", 1, 31, 2, 3)
        self.width = self.number(panel, "Ширина элемента", 1, 31, 2, 3)
        ttk.Label(panel, text="Свой элемент (0 и 1 по строкам)").pack(anchor="w")
        self.custom = tk.Text(panel, width=24, height=6)
        self.custom.insert("1.0", "010\n111\n010")
        self.custom.pack(fill="x")
        self.button = ttk.Button(panel, text="Применить", command=self.run)
        self.button.pack(fill="x", pady=6)
        ttk.Button(panel, text="Сохранить результат...", command=self.save).pack(fill="x")
        self.bar = ttk.Progressbar(panel, mode="indeterminate")
        self.bar.pack(fill="x", pady=6)
        self.status = ttk.Label(panel, wraplength=200)
        self.status.pack(anchor="w")
        self.views = []
        for column, title in enumerate(("До", "После")):
            frame = ttk.Frame(window, padding=8)
            frame.pack(side="left")
            ttk.Label(frame, text=title).pack()
            picture = tk.Canvas(frame, width=420, height=320)
            picture.pack()
            chart = tk.Canvas(frame, width=420, height=160, background="white")
            chart.pack()
            self.views.append((picture, chart))
        self.load(sorted((ROOT / "images").glob("*.png"))[0])

    def combo(self, parent, label, values):
        ttk.Label(parent, text=label).pack(anchor="w")
        box = ttk.Combobox(parent, values=values, state="readonly", width=28)
        box.current(0)
        box.pack(fill="x")
        return box

    def number(self, parent, label, low, high, step, value):
        ttk.Label(parent, text=label).pack(anchor="w")
        variable = tk.StringVar(value=str(value))
        ttk.Spinbox(parent, from_=low, to=high, increment=step, textvariable=variable).pack(fill="x")
        variable.set(str(value))
        return variable

    def open_file(self, folder=None):
        path = filedialog.askopenfilename(initialdir=folder, filetypes=[("Изображения", "*.png *.jpg *.jpeg *.bmp *.tif")])
        if path:
            self.load(path)

    def open_sample(self):
        self.open_file(ROOT / "images")

    def load(self, path):
        try:
            self.original = np.array(Image.open(path).convert("RGB"))
        except OSError as error:
            messagebox.showerror("Ошибка", str(error))
            return
        self.show_source()

    def show_source(self):
        self.source = buffer.grayscale(self.original) if self.gray.get() else self.original
        self.result = None
        self.show(0, self.source)
        self.views[1][0].delete("all")
        self.views[1][1].delete("all")

    def show(self, side, data):
        picture, chart = self.views[side]
        image = Image.fromarray(data)
        image.thumbnail((420, 320))
        self.photos[side] = ImageTk.PhotoImage(image)
        picture.delete("all")
        picture.create_image(210, 160, image=self.photos[side])
        counts = buffer.histogram(data if data.ndim == 2 else buffer.grayscale(data))
        peak = max(int(counts.max()), 1)
        chart.delete("all")
        for level in range(256):
            x = 18 + level * 1.5
            chart.create_line(x, 145, x, 145 - 135 * counts[level] / peak)
        chart.create_text(18, 153, text="0")
        chart.create_text(400, 153, text="255")

    def element(self):
        if self.shape.get() != "Свой":
            return morphology.structuring_element(self.shape.get(), int(self.height.get()), int(self.width.get()))
        rows = self.custom.get("1.0", "end").split()
        if not rows or len({len(r) for r in rows}) != 1 or set("".join(rows)) - {"0", "1"} or "1" not in "".join(rows):
            raise ValueError("Элемент: строки одной длины из 0 и 1, хотя бы одна 1")
        return np.array([[int(c) for c in r] for r in rows], np.uint8)

    def operation(self):
        mode = buffer.REFLECT if self.border.get() == "Reflect" else buffer.CLAMP
        name = self.method.get()
        if name in morphology.OPERATIONS:
            element = self.element()
            return lambda c: morphology.OPERATIONS[name](c, element, mode)
        if name == "Нерезкое маскирование":
            radius, sigma, strength = int(self.radius.get()), float(self.sigma.get()), float(self.strength.get())
            if radius < 0 or sigma <= 0:
                raise ValueError("Радиус и сигма должны быть положительными")
            return lambda c: filters.unsharp_mask(c, radius, sigma, strength, mode)
        kernel = filters.LAPLACE8 if name.endswith("8") else filters.LAPLACE4
        if name == "Отклик ВЧ-фильтра":
            return lambda c: filters.high_pass(c, kernel, mode)
        strength = float(self.strength.get())
        return lambda c: filters.laplacian_sharpen(c, kernel, strength, mode)

    def run(self):
        try:
            function = self.operation()
        except ValueError as error:
            messagebox.showerror("Ошибка", str(error))
            return
        self.button.state(["disabled"])
        self.bar.start()
        self.status["text"] = "Обработка..."
        threading.Thread(target=self.work, args=(function, self.source), daemon=True).start()
        self.window.after(50, self.poll)

    def work(self, function, source):
        try:
            start = time.perf_counter()
            result = buffer.per_channel(source, lambda c: function(np.ascontiguousarray(c)))
            self.results.put((source, result, f"{(time.perf_counter() - start) * 1000:.0f} мс"))
        except Exception as error:
            self.results.put((source, None, f"Ошибка: {error}"))

    def poll(self):
        if self.results.empty():
            self.window.after(50, self.poll)
            return
        source, result, message = self.results.get()
        self.bar.stop()
        self.button.state(["!disabled"])
        self.status["text"] = message
        if result is not None and source is self.source:
            self.result = result
            self.show(1, result)

    def save(self):
        if self.result is None:
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png"), ("BMP", "*.bmp")])
        if path:
            Image.fromarray(self.result).save(path)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
