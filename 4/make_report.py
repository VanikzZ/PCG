import io
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches

import bench

document = Document()


def table(title, head, rows, note=""):
    document.add_heading(title, 2)
    if note:
        document.add_paragraph(note)
    t = document.add_table(rows=1, cols=len(head), style="Light Grid Accent 1")
    for cell, text in zip(t.rows[0].cells, head):
        cell.text = text
    for row in rows:
        for cell, value in zip(t.add_row().cells, row):
            cell.text = str(value)


def text(title, body):
    document.add_heading(title, 1)
    document.add_paragraph(body)


document.add_heading("Лабораторная работа 4. Базовые растровые алгоритмы", 0)
text("Архитектура", "engine.py: алгоритмы, единственный способ вывода set_pixel(x, y, intensity) в числовой массив. main.py: VirtualGrid (матрица), GridPainter (сетка, оси, увеличенные пиксели по готовому массиву), окно. bench.py: стресс-тест без UI.")
text("Привязка координат к сетке", "Пиксель (x, y) занимает квадрат [x-0,5; x+0,5]×[y-0,5; y+0,5], его центр в целой точке. Начало координат в центре массива, ось Y вверх: строка = y + H//2, столбец = x + W//2. Вещественные значения округляются floor(v + 0,5).")

document.add_heading("Примеры вычислений: отрезок (0,0)–(8,3)", 1)
table("Пошаговый", ["x", "y = 0,375x", "пиксель"], [(x, 0.375 * x, f"({x}, {math.floor(0.375 * x + 0.5)})") for x in range(9)])
table("ЦДА", ["i", "x", "y", "пиксель"], [(i, i, 0.375 * i, f"({i}, {math.floor(0.375 * i + 0.5)})") for i in range(9)], "n = 8, шаг x = 1, шаг y = 0,375.")

rows, x, y, e = [], 0, 0, 5
while True:
    d = 2 * e
    move = []
    before = e
    pixel = f"({x}, {y})"
    if x == 8 and y == 3:
        rows.append((pixel, before, d, "конец"))
        break
    if d >= -3:
        e -= 3
        x += 1
        move.append("x+1")
    if d <= 8:
        e += 8
        y += 1
        move.append("y+1")
    rows.append((pixel, before, d, ", ".join(move)))
table("Брезенхем", ["пиксель", "e", "2e", "действие"], rows, "dx = 8, dy = -3, e = 5. Если 2e ≥ dy: e += dy, x+1. Если 2e ≤ dx: e += dx, y+1.")
table("Ву", ["x", "y", "нижний пиксель, α", "верхний пиксель, α"], [(x, 0.375 * x, f"{int(0.375 * x)}: {1 - 0.375 * x % 1:.3f}", f"{int(0.375 * x) + 1}: {0.375 * x % 1:.3f}") for x in range(9)], "Дробная часть y делит яркость между двумя соседними пикселями, сумма равна 1. Это сглаживает ступеньки.")
table("Кастл-Питвей", ["x", "y", "m1", "m2"], [(5, 3, "s", "d"), (2, 3, "s", "sd"), (2, 1, "sds", "sd"), (1, 1, "sds", "sdsds")], "s: шаг по главной оси, d: диагональный. a = 8, b = 3, начало x = a-b, y = b. Пока x ≠ y, из большего вычитается меньшее, строки склеиваются (вторая переворачивается). Итог m2 + reverse(m1) = sdsdssds: 8 шагов, из них 3 диагональных.")

rows, x, y, d = [], 0, 8, -13
while x <= y:
    before = (x, y, d)
    if d < 0:
        d += 4 * x + 6
    else:
        d += 4 * (x - y) + 10
        y -= 1
    x += 1
    rows.append((f"({before[0]}, {before[1]})", before[2], d))
table("Окружность Брезенхема, R = 8", ["пиксель октанта", "d", "новое d"], rows, "d0 = 3 - 2R = -13. d < 0: d += 4x+6, иначе d += 4(x-y)+10 и y-1. Остальные 7 октантов получаются симметрией.")

text("Алгоритм Питвея для эллипса", "Кастл-Питвей (1987) строит отрезки. Для конических сечений предназначен алгоритм Питвея (1967) со знаком неявной функции в средней точке. Здесь реализован его целочисленный частный случай для эллипса b²x² + a²y² = a²b² с осями, параллельными координатным. Решающая переменная умножена на 4, чтобы не было дробей: d0 = 4b² - 4a²b + a². Пока 2b²x < 2a²y, шаг идёт по x, затем по y.")

document.add_heading("Временные характеристики", 1)
charts = bench.benchmark()
for title, xs, series in charts:
    figure = plt.figure(figsize=(7, 3.3))
    for name, values in series.items():
        plt.plot(xs, values, marker="o", label=name)
    plt.title(title)
    plt.ylabel("мс")
    plt.legend(fontsize=8)
    plt.tight_layout()
    stream = io.BytesIO()
    figure.savefig(stream, format="png", dpi=120)
    plt.close(figure)
    document.add_picture(stream, width=Inches(6))
    table(title, ["параметр"] + list(series), [[x] + [f"{series[n][i]:.1f}" for n in series] for i, x in enumerate(xs)])

long = {name: values[-1] for name, values in charts[1][2].items()}
text("Анализ", f"Все алгоритмы имеют сложность O(N·L). На шаг отрезка: пошаговый делает вещественное умножение, сложение и округление; ЦДА два вещественных сложения и два округления; Брезенхем только целочисленные сложения, сравнения и удвоение. По классической модели, где вещественные операции намного дороже целых, ЦДА должен быть медленнее Брезенхема. Замер для 100 000 отрезков длиной 400: ЦДА {long['ЦДА']:.0f} мс, Брезенхем {long['Брезенхем']:.0f} мс. " + ("Теория подтвердилась." if long["ЦДА"] > long["Брезенхем"] else "Классический прогноз на этой машине не подтвердился. Вероятное объяснение: современный процессор выполняет вещественное сложение почти так же быстро, как целое, а у Брезенхема два зависящих от данных ветвления в каждом шаге, которые плохо предсказываются. Преимущество Брезенхема проявляется на оборудовании без быстрого FPU и в точности: накопленной ошибки округления нет.") + " Кастл-Питвей медленнее из-за выделения и склейки массивов шагов. Ву считает две яркости на шаг. Окружности: время растёт линейно с количеством и радиусом.")
document.save("Отчет_ЛР4.docx")
print(long)
