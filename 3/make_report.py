import io
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from docx import Document
from docx.shared import Inches
from PIL import Image

from core import buffer, filters, morphology

document = Document()
document.add_heading("Лабораторная работа 3. Вариант 18", 0)
document.add_paragraph("Задание: фильтры повышения резкости и морфологическая обработка изображений.")

sections = {
    "Архитектура": "Интерфейс (main.py, Tkinter), слой доступа к пикселям (core/buffer.py), алгоритмы (core/filters.py, core/morphology.py). Изображение представлено массивом яркостей, вся обработка выполняется вложенными циклами, скомпилированными Numba в машинный код. Строки распределяются по потокам через prange. Pillow используется только для чтения и записи файлов.",
    "Обработка краёв": "Clamp повторяет граничный пиксель. Reflect зеркально отражает изображение относительно границы с периодом 2n, поэтому работает и при радиусе больше размера картинки.",
    "Повышение резкости": "Лапласиан оценивает вторую производную яркости. Результат g = f - k·∇²f усиливает перепады; маска с 8 соседями учитывает диагонали и действует сильнее. Нерезкое маскирование: g = f + k·(f - G(f)), при k > 1 это фильтрация с подъёмом высоких частот. Гауссово размытие разделяемо: проход по строкам и проход по столбцам дают O(K·N²) вместо O(K²·N²). Все ВЧ-фильтры усиливают и шум. Отклик фильтра выводится со сдвигом 128 и масштабом 0,5.",
    "Морфология": "Эрозия берёт минимум, дилатация максимум по структурирующему элементу (для дилатации элемент отражается). Размыкание (эрозия, затем дилатация) убирает мелкие светлые детали, замыкание убирает тёмные. Градиент D - E выделяет контуры. Top-Hat (f - размыкание) извлекает мелкие светлые детали, Black-Hat (замыкание - f) мелкие тёмные, в том числе на неравномерном фоне. Цветные изображения обрабатываются по каналам.",
}
for title, text in sections.items():
    document.add_heading(title, 1)
    document.add_paragraph(text)

mode = buffer.REFLECT


def rect(size, shape="Прямоугольник"):
    return morphology.structuring_element(shape, size, size)


cases = [
    ("01_blurred", "Нерезкое маскирование, r=4, σ=2, k=2", lambda c: filters.unsharp_mask(c, 4, 2.0, 2.0, mode), "Границы фигур и текста стали круче; у контрастных краёв возможны ореолы."),
    ("02_blurred_low_contrast", "Лапласиан, 8 соседей, k=1", lambda c: filters.laplacian_sharpen(c, filters.LAPLACE8, 1.0, mode), "Перепады подчёркнуты, диапазон гистограммы у краёв расширился, общий контраст фона остался низким."),
    ("03_salt_noise", "Размыкание 3×3", lambda c: morphology.opening(c, rect(3), mode), "Белые импульсы удалены, пик гистограммы на 255 почти исчез."),
    ("04_pepper_noise", "Замыкание 3×3", lambda c: morphology.closing(c, rect(3), mode), "Чёрные точки заполнены, пик на 0 почти исчез."),
    ("05_bright_dots_uneven", "Top-Hat, эллипс 15×15", lambda c: morphology.top_hat(c, rect(15, "Эллипс"), mode), "Неравномерный фон подавлен, остались точки."),
    ("06_dark_text_uneven", "Black-Hat, прямоугольник 9×9", lambda c: morphology.black_hat(c, rect(9), mode), "Текст отделён от градиентного фона."),
    ("07_shapes_contours", "Морфологический градиент 3×3", lambda c: morphology.gradient(c, rect(3), mode), "Остались только контуры объектов."),
]

document.add_heading("Эксперименты", 1)
for name, title, function, conclusion in cases:
    source = np.array(Image.open(f"images/{name}.png"))
    result = function(source)
    figure, axes = plt.subplots(2, 2, figsize=(8, 5))
    for column, (label, data) in enumerate((("До", source), ("После", result))):
        axes[0, column].imshow(data, cmap="gray", vmin=0, vmax=255)
        axes[0, column].set_title(label)
        axes[0, column].axis("off")
        axes[1, column].bar(range(256), buffer.histogram(data), width=1)
        axes[1, column].set_yscale("log")
    figure.tight_layout()
    stream = io.BytesIO()
    figure.savefig(stream, format="png", dpi=110)
    plt.close(figure)
    document.add_heading(f"{title} ({name})", 2)
    document.add_picture(stream, width=Inches(6))
    document.add_paragraph(conclusion)

document.add_heading("Время работы", 1)
large = np.random.default_rng(1).integers(0, 256, (2160, 3840), dtype=np.uint8)
kernel = filters.gaussian_kernel(7, 3.0)
square = np.outer(kernel, kernel)
for title, function in (
    ("Гаусс 15×15, разделяемый", lambda: filters.gaussian_blur(large, 7, 3.0, mode)),
    ("Гаусс 15×15, двумерная свёртка", lambda: filters.convolve(buffer.pad(large, 7, 7, mode), square)),
    ("Эрозия 15×15", lambda: morphology.erode(large, rect(15), mode)),
):
    function()
    start = time.perf_counter()
    function()
    text = f"{title}, 3840×2160: {(time.perf_counter() - start) * 1000:.0f} мс"
    print(text)
    document.add_paragraph(text)
document.save("Отчет.docx")
