import io
import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image

from core import buffer, filters, morphology

st.set_page_config(page_title="Лабораторная 3, вариант 18", layout="wide")


@st.cache_resource
def get_lock():
    return threading.Lock()


st.title("Обработка изображений: резкость и морфология")

samples = sorted(Path(__file__).parent.joinpath("images").glob("*.png"))
with st.sidebar:
    upload = st.file_uploader("Своё изображение", type=["png", "jpg", "jpeg", "bmp", "tif"])
    sample = st.selectbox("Или тестовое", samples, format_func=lambda p: p.stem)
    gray = st.checkbox("В оттенках серого")
    border = st.radio("Обработка краёв", ["Reflect", "Clamp"], horizontal=True)
    mode = buffer.REFLECT if border == "Reflect" else buffer.CLAMP
    section = st.radio("Раздел", ["Повышение резкости", "Морфология"])

    if section == "Повышение резкости":
        method = st.selectbox("Метод", ["Лапласиан (4 соседа)", "Лапласиан (8 соседей)", "Нерезкое маскирование", "Отклик ВЧ-фильтра"])
        kernel = filters.LAPLACE8 if "8" in method else filters.LAPLACE4
        if method == "Нерезкое маскирование":
            radius = st.slider("Радиус", 1, 15, 3)
            sigma = st.slider("Сигма", 0.3, 8.0, 1.5)
            strength = st.slider("Сила (>1 — подъём ВЧ)", 0.1, 5.0, 1.5)
            function = lambda c: filters.unsharp_mask(c, radius, sigma, strength, mode)
        elif method == "Отклик ВЧ-фильтра":
            function = lambda c: filters.high_pass(c, kernel, mode)
        else:
            strength = st.slider("Сила", 0.1, 3.0, 1.0)
            function = lambda c: filters.laplacian_sharpen(c, kernel, strength, mode)
    else:
        operation = st.selectbox("Операция", list(morphology.OPERATIONS))
        shape = st.selectbox("Структурирующий элемент", ["Прямоугольник", "Крест", "Эллипс", "Ромб", "Свой"])
        height = st.slider("Высота", 1, 31, 3, step=2)
        width = st.slider("Ширина", 1, 31, 3, step=2)
        element = morphology.structuring_element(shape, height, width)
        if shape == "Свой":
            table = pd.DataFrame(element.astype(bool), columns=[str(i) for i in range(width)])
            element = st.data_editor(table, key=f"se{height}x{width}").to_numpy().astype(np.uint8)
        else:
            st.image(element * 255, width=120)
        function = lambda c: morphology.OPERATIONS[operation](c, element, mode)
        if not element.any():
            st.warning("Отметьте хотя бы одну ячейку элемента")
            st.stop()

image = np.array(Image.open(upload or sample).convert("RGB"))
if gray:
    image = buffer.grayscale(image)

bar = st.progress(0, "Обработка...")
with get_lock():
    start = time.perf_counter()
    channels = [image] if image.ndim == 2 else [image[:, :, i] for i in range(3)]
    results = []
    for number, channel in enumerate(channels, 1):
        results.append(function(np.ascontiguousarray(channel)))
        bar.progress(number / len(channels), "Обработка...")
    elapsed = time.perf_counter() - start
bar.empty()
result = results[0] if image.ndim == 2 else np.stack(results, axis=2)

before, after = st.columns(2)
for column, title, data in ((before, "До", image), (after, "После", result)):
    with column:
        st.subheader(title)
        st.image(data, width="stretch")
        level = data if data.ndim == 2 else buffer.grayscale(data)
        st.bar_chart(pd.DataFrame({"пиксели": buffer.histogram(level)}))

st.caption(f"{image.shape[1]}×{image.shape[0]}, {elapsed * 1000:.1f} мс")
output = io.BytesIO()
Image.fromarray(result).save(output, "PNG")
st.download_button("Скачать результат", output.getvalue(), "result.png", "image/png")
