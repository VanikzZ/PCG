import io
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from docx import Document
from docx.shared import Inches

import clip
from tree import Quadtree, query

document = Document()


def text(title, body):
    document.add_heading(title, 1)
    document.add_paragraph(body)


def plot(title, label, xs, series):
    figure = plt.figure(figsize=(7, 3.3))
    for name, values in series.items():
        plt.plot(xs, values, marker="o", label=name)
    plt.title(title)
    plt.xlabel(label)
    plt.ylabel("мс")
    plt.legend(fontsize=8)
    plt.tight_layout()
    stream = io.BytesIO()
    figure.savefig(stream, format="png", dpi=120)
    plt.close(figure)
    document.add_picture(stream, width=Inches(6))


def segments(n):
    rng = np.random.default_rng(1)
    start = rng.uniform(-500, 500, (n, 2))
    return np.hstack((start, start + rng.uniform(-4, 4, (n, 2))))


window = np.array([-80.0, -60.0, 80.0, 60.0])
poly = np.array([(-80, -60), (80, -60), (110, 20), (0, 90), (-100, 20)], float)


def measure(tree, kind, area=window):
    out = np.empty_like(tree.data)
    best = 1e9
    for _ in range(5):
        start = time.perf_counter()
        count, ops = query(tree.data, tree.boxes, tree.ranges, tree.children, area, poly, kind, out)
        best = min(best, time.perf_counter() - start)
    return best * 1000, ops, count


document.add_heading("Лабораторная работа 5. Отсечение отрезков и многоугольников. Вариант 18", 0)
text("Задание", "Алгоритм средней точки (прямоугольное окно) и отсечение отрезков выпуклым многоугольником (Сайрус-Бек). Дополнительно: Сазерленд-Коэн, Лианг-Барски, отсечение невыпуклых многоугольников, Quadtree.")
text("Средняя точка", "Для концов строятся 4-битовые коды. Оба нуля: отрезок виден. Побитовое И не ноль: отрезок отброшен. Иначе отрезок делится пополам, и половины проверяются снова, пока длина не станет меньше ε = 1e-7. Крайние видимые параметры дают результат. Деление пополам не требует вычисления пересечений с прямыми.")
text("Сайрус-Бек", "Для каждого ребра отсекателя с внутренней нормалью решается P(t) = P1 + t(P2 - P1). Знак знаменателя показывает вход или выход. Видим отрезок от максимального t входа до минимального t выхода. При нулевом знаменателе отрезок параллелен ребру и отбрасывается, если лежит снаружи.")
text("Отсечение многоугольников", "Использован графовый вариант подхода Уайлера-Атертона: все рёбра обоих многоугольников разбиваются в точках пересечения, остаются фрагменты, по одну сторону от которых лежит результат, а по другую нет (правило чётности), затем они сшиваются в контуры. Так обрабатываются вогнутость, дыры, самопересечения и касания вершин. Классического обхода двух связных списков с пометками вход/выход здесь нет. Сложность O(n²) по числу рёбер. Очень тонкие детали (порядка 1e-5) не различаются.")
text("Устойчивость и фильтрация", "Сравнения с границами идут с ε = 1e-7, точка на границе считается внутренней. Коды AABB отбрасывают отрезки без вычисления пересечений.")
text("Quadtree", "Отрезки сортируются по коду Мортона центра, узел хранит диапазон массива и общий габарит. Узел вне окна пропускается целиком, узел внутри окна принимается без отсечения, в остальных случаях обход идёт вглубь. Стоимость зависит от числа узлов на границе окна и числа выводимых отрезков K; перебор O(N) заменяется на величину, близкую к логарифмической по N только при малом K.")

warm = Quadtree(segments(100), 2)
for kind in range(4):
    measure(warm, kind)

document.add_heading("Сравнение алгоритмов, 500 000 отрезков, без дерева", 1)
flat = Quadtree(segments(500000), 0)
table = document.add_table(rows=1, cols=4, style="Light Grid Accent 1")
for cell, value in zip(table.rows[0].cells, ("Алгоритм", "мс", "Умн./дел.", "Видимых")):
    cell.text = value
for kind, name in enumerate(clip.ALGORITHMS):
    ms, ops, count = measure(flat, kind, np.array([-100.0, -60, 110, 90]) if kind == 3 else window)
    print(name, round(ms, 2), ops, count)
    for cell, value in zip(table.add_row().cells, (name, f"{ms:.1f}", ops, count)):
        cell.text = str(value)
document.add_paragraph("Лианг-Барски и средняя точка считают операции и для отрезков внутри окна, Сазерленд-Коэн такие принимает по кодам сразу. У Сайруса-Бека отсекатель пятиугольный, поэтому с оконными алгоритмами он напрямую не сравним. У средней точки умножения это деления отрезка пополам: операции дешёвые, но их много на каждый пересекающий отрезок.")

depths = list(range(0, 10))
data = segments(500000)
results = {name: [] for name in clip.ALGORITHMS[:3]}
for depth in depths:
    tree = Quadtree(data, depth)
    for kind, name in enumerate(results):
        results[name].append(measure(tree, kind)[0])
    print(depth, [round(v[-1], 2) for v in results.values()])
document.add_heading("Время от глубины дерева (N = 500 000)", 1)
plot("Время отсечения", "глубина", depths, results)

counts = [50000, 100000, 250000, 500000, 1000000]
density = {"Без дерева": [], "Quadtree, глубина 7": []}
for n in counts:
    data = segments(n)
    density["Без дерева"].append(measure(Quadtree(data, 0), 0)[0])
    density["Quadtree, глубина 7"].append(measure(Quadtree(data, 7), 0)[0])
print(density)
document.add_heading("Время от плотности данных (средняя точка)", 1)
plot("Время отсечения", "число отрезков", counts, density)
document.add_paragraph("Бюджет кадра при 60 FPS равен 16,7 мс. Замеры выше относятся только к отсечению, без растеризации и вывода на экран; полное время кадра программа показывает слева.")
document.save("Отчет_ЛР5.docx")
