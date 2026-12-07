import tkinter as tk
from tkinter import filedialog
import threading
from PIL import Image, ImageTk
from image_buffer import ImageBuffer
from algorithms.contrast import equalize_histogram, clahe
from algorithms.morphology import get_structuring_element, morphological_gradient

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Лабораторная 3 (RGB)")
        self.geometry("1200x700")
        self.buffer = None
        
        top = tk.Frame(self)
        top.pack(fill=tk.X, pady=5)
        
        tk.Button(top, text="Загрузить", command=self.load_img).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Сбросить", command=self.reset).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Эквализация", command=self.run_equalize).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="CLAHE", command=self.run_clahe).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Градиент (Морф.)", command=self.run_gradient).pack(side=tk.LEFT, padx=5)
        
        center_frame = tk.Frame(self)
        center_frame.pack(fill=tk.BOTH, expand=True)
        
        self.panel_before = tk.Label(center_frame, text="До")
        self.panel_before.pack(side=tk.LEFT, expand=True)
        self.panel_after = tk.Label(center_frame, text="После")
        self.panel_after.pack(side=tk.LEFT, expand=True)

    def load_img(self):
        path = filedialog.askopenfilename()
        if not path: 
            return
        
        img = Image.open(path).convert("RGB")
        img.thumbnail((500, 600), Image.Resampling.LANCZOS)
        
        w, h = img.size
        self.buffer = ImageBuffer(w, h, 3)
        self.buffer.data = bytearray(img.tobytes())
        
        self.show_image(self.buffer, self.panel_before)
        self.panel_after.config(image="", text="После")

    def reset(self):
        if self.buffer:
            self.show_image(self.buffer, self.panel_after)

    def show_image(self, buf, panel):
        img = Image.frombytes("RGB", (buf.width, buf.height), bytes(buf.data))
        photo = ImageTk.PhotoImage(img)
        panel.config(image=photo, text="")
        panel.image = photo

    def run_in_thread(self, func, panel):
        if not self.buffer:
            return
        def worker():
            result = func(self.buffer)
            self.after(0, lambda: self.show_image(result, panel))
        threading.Thread(target=worker, daemon=True).start()

    def run_equalize(self): 
        self.run_in_thread(equalize_histogram, self.panel_after)
        
    def run_clahe(self): 
        self.run_in_thread(lambda b: clahe(b, tile_size=8), self.panel_after)
    
    def run_gradient(self): 
        def process(b):
            se = get_structuring_element("square", 3)
            return morphological_gradient(b, se)
        self.run_in_thread(process, self.panel_after)