from docx import Document

import geometry as g

document = Document()


def text(title, body):
    document.add_heading(title, 1)
    document.add_paragraph(body)


def matrix(title, m):
    document.add_paragraph(title)
    run = document.add_paragraph().add_run(g.format_matrix(m))
    run.font.name = "Courier New"


document.add_heading("Лабораторная работа 6 (a, b, c). Трехмерная визуализация", 0)
text("6a. Каркасная модель", "Объект: первая буква фамилии. Задан массивом вершин в однородных координатах (x, y, z, 1) и массивом рёбер. Контур буквы повторяется на передней (z = 0,5) и задней (z = -0,5) гранях, соответствующие вершины соединены рёбрами. Контуры букв получены из шрифта DejaVu Sans Bold и сохранены в letters.json.")
text("6b. Преобразования", "Точки задаются столбцами, новое преобразование умножается слева: M = M_шаг · M. К исходным вершинам всегда применяется итоговая матрица, поэтому ошибка не накапливается в координатах. Вращение вокруг произвольной оси: M = T(P) · R(u, φ) · T(-P), где R задаётся формулой Родрига, u единичный вектор оси.")
matrix("Перенос T(1, 0, 0):", g.translation(1, 0, 0))
matrix("Масштаб S(1,5; 1,5; 1,5):", g.scaling(1.5, 1.5, 1.5))
step = g.rotation((1, 0, 0), (0, 1, 0), 90)
matrix("Поворот на 90° вокруг оси через (1, 0, 0) вдоль Y:", step)
total = g.multiply(step, g.multiply(g.scaling(1.5, 1.5, 1.5), g.translation(1, 0, 0)))
matrix("Итоговая матрица: сначала перенос, затем масштаб, затем поворот:", total)
result = g.apply(total, [1, 2, 0.5, 1])
document.add_paragraph("Пример: вершина (1; 2; 0,5) переходит в (" + "; ".join(f"{v:.2f}" for v in result[:3]) + ").")
text("6c. Ортографические проекции", "Проекция обнуляет координату, перпендикулярную плоскости. На экран выводятся две оставшиеся координаты.")
for plane in g.PROJECTIONS:
    matrix(f"Проекция на {plane}:", g.projection(plane))
text("Интерфейс", "Четыре области: аксонометрия (поворот камеры мышью не меняет объект) и проекции Oxy, Oxz, Oyz с осями и делениями. Колесо мыши меняет масштаб отображения.")
document.save("Отчет_ЛР6.docx")
