import math
import tkinter as tk
from tkinter import messagebox, ttk

import geometry as g

AXES = (("X", "#c00"), ("Y", "#080"), ("Z", "#00c"))


class App:
    def __init__(self, root):
        root.title("Лабораторная 6: 3D-буква")
        root.geometry("1200x760")
        panel = ttk.Frame(root, padding=8)
        panel.pack(side="left", fill="y")
        ttk.Label(panel, text="Первая буква фамилии").pack(anchor="w")
        self.letter = ttk.Combobox(panel, values=list(g.LETTERS), state="readonly", width=8)
        self.letter.set("А")
        self.letter.pack(anchor="w")
        self.letter.bind("<<ComboboxSelected>>", lambda e: self.reset())
        self.move = self.group(panel, "Перенос dx dy dz", (1, 0, 0), self.translate)
        self.size = self.group(panel, "Масштаб sx sy sz (от начала координат)", (1.5, 1.5, 1.5), self.scale)
        self.point = self.fields(panel, "Точка на оси вращения", (0, 0, 0))
        self.direction = self.fields(panel, "Направление оси", (0, 1, 0))
        self.angle = self.group(panel, "Угол, градусы", (30,), self.rotate)
        ttk.Button(panel, text="Сбросить", command=self.reset).pack(fill="x", pady=4)
        ttk.Button(panel, text="Массив вершин", command=self.show_vertices).pack(fill="x")
        self.text = tk.Text(panel, width=34, height=17, font=("Courier", 9))
        self.text.pack(pady=6)
        self.canvas = tk.Canvas(root, background="white")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.orbit)
        self.canvas.bind("<MouseWheel>", lambda e: self.zoom(1.1 if e.delta > 0 else 0.9))
        self.canvas.bind("<Button-4>", lambda e: self.zoom(1.1))
        self.canvas.bind("<Button-5>", lambda e: self.zoom(0.9))
        self.yaw, self.pitch, self.unit = -35.0, 25.0, 40.0
        self.reset()

    def fields(self, parent, label, values):
        ttk.Label(parent, text=label).pack(anchor="w", pady=(6, 0))
        row = ttk.Frame(parent)
        row.pack(anchor="w")
        variables = [tk.StringVar(value=str(v)) for v in values]
        for v in variables:
            ttk.Entry(row, textvariable=v, width=8).pack(side="left")
        return variables

    def group(self, parent, label, values, command):
        variables = self.fields(parent, label, values)
        ttk.Button(parent, text="Применить", command=command).pack(fill="x")
        return variables

    def read(self, variables):
        values = [float(v.get().replace(",", ".")) for v in variables]
        if not all(math.isfinite(v) and abs(v) <= 1000 for v in values):
            raise ValueError("Числа должны быть по модулю не больше 1000")
        return values

    def transform(self, build):
        try:
            step = build()
        except ValueError as error:
            messagebox.showerror("Ошибка", str(error))
            return
        self.total = g.multiply(step, self.total)
        self.report(step)
        self.draw()

    def translate(self):
        self.transform(lambda: g.translation(*self.read(self.move)))

    def scale(self):
        self.transform(lambda: g.scaling(*self.read(self.size)))

    def rotate(self):
        self.transform(lambda: g.rotation(self.read(self.point), self.read(self.direction), self.read(self.angle)[0]))

    def report(self, step):
        self.text.delete("1.0", "end")
        self.text.insert("end", f"Последнее преобразование:\n{g.format_matrix(step)}\n\nИтоговая матрица:\n{g.format_matrix(self.total)}\n")
        for plane in g.PROJECTIONS:
            self.text.insert("end", f"\nПроекция {plane}:\n{g.format_matrix(g.projection(plane))}\n")

    def reset(self):
        self.vertices, self.edges = g.build_letter(self.letter.get())
        self.total = g.identity()
        self.report(g.identity())
        self.draw()

    def current(self):
        return [g.apply(self.total, v) for v in self.vertices]

    def show_vertices(self):
        window = tk.Toplevel()
        window.title("Вершины: исходные и преобразованные")
        text = tk.Text(window, width=62, height=30, font=("Courier", 10))
        text.pack(fill="both", expand=True)
        for i, (a, b) in enumerate(zip(self.vertices, self.current())):
            text.insert("end", f"{i:3} " + " ".join(f"{v:7.2f}" for v in a[:3]) + "  -> " + " ".join(f"{v:7.2f}" for v in b[:3]) + "\n")

    def view(self, p):
        a, b = math.radians(self.yaw), math.radians(self.pitch)
        x = p[0] * math.cos(a) + p[2] * math.sin(a)
        z = -p[0] * math.sin(a) + p[2] * math.cos(a)
        return x, p[1] * math.cos(b) - z * math.sin(b)

    def draw(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width() / 2, c.winfo_height() / 2
        if w < 50:
            return
        points = self.current()
        panes = [("3D (аксонометрия)", self.view, (0, 1, 2))]
        for plane, (i, j) in g.PROJECTIONS.items():
            matrix = g.projection(plane)
            panes.append((f"Проекция {plane}", lambda p, m=matrix, i=i, j=j: (g.apply(m, p)[i], g.apply(m, p)[j]), (i, j)))
        for number, (title, project, axes) in enumerate(panes):
            left, top = number % 2 * w, number // 2 * h
            ox, oy = left + w / 2, top + h / 2

            def screen(p):
                u, v = project(p)
                return ox + u * self.unit, oy - v * self.unit

            reach = min(w, h) / 2 / self.unit * 0.85
            for axis in axes:
                name, color = AXES[axis]
                end = [0, 0, 0, 1]
                end[axis] = reach
                c.create_line(*screen([0, 0, 0, 1]), *screen(end), fill=color, arrow="last")
                c.create_text(*screen(end), text=name, fill=color, anchor="sw")
                for tick in range(1, int(reach) + 1):
                    mark = [0, 0, 0, 1]
                    mark[axis] = tick
                    x, y = screen(mark)
                    c.create_oval(x - 2, y - 2, x + 2, y + 2, fill=color, outline=color)
                    if number:
                        c.create_text(x, y + 9, text=str(tick), fill=color, font=("Arial", 7))
            for a, b in self.edges:
                c.create_line(*screen(points[a]), *screen(points[b]))
            c.create_text(left + 8, top + 8, text=title, anchor="nw")
            c.create_rectangle(left + 2, top + 2, left + w - 2, top + h - 2, outline="#aaa")

    def press(self, event):
        self.last = event.x, event.y

    def orbit(self, event):
        self.yaw += (event.x - self.last[0]) * 0.5
        self.pitch += (event.y - self.last[1]) * 0.5
        self.last = event.x, event.y
        self.draw()

    def zoom(self, factor):
        self.unit = min(max(self.unit * factor, 5), 200)
        self.draw()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
