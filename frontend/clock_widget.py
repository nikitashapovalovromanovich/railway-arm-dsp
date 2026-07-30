import tkinter as tk
from tkinter import simpledialog, ttk
from datetime import datetime
from draggable import DraggableMixin


class ClockWidget(DraggableMixin):
    # Виджет для отображения текущей даты и времени
    
    def __init__(self, canvas, x, y, font_size=16, show_seconds=True, show_date=True, text_color="white"):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.font_size = font_size
        self.show_seconds = show_seconds
        self.show_date = show_date
        self.text_color = text_color
        
        self.text_id = None
        self.line_ids = []  # Для совместимости с DraggableMixin
        self.section = None
        self.update_id = None  # ID для after-обновления
        
        self.draw()
        self.enable_drag()
        self.start_updating()
    
    def get_time_string(self):
        # Возвращает строку с текущим временем и датой
        now = datetime.now()
        
        # Форматируем время
        if self.show_seconds:
            time_str = now.strftime("%H:%M:%S")
        else:
            time_str = now.strftime("%H:%M")
        
        # Форматируем дату
        if self.show_date:
            date_str = now.strftime("%d.%m.%Y")
            return f"{time_str}\n{date_str}"
        else:
            return time_str
    
    def draw(self):
        # Отрисовывает виджет на canvas (без рамки)
        text = self.get_time_string()
        
        # Текст без фона
        self.text_id = self.canvas.create_text(
            self.x, self.y,
            text=text,
            fill=self.text_color,
            font=("Times New Roman", self.font_size, "bold"),
            anchor="center"
        )
        self.line_ids.append(self.text_id)
        
        # Привязываем обработчики событий
        self.bind_events()
    
    def bind_events(self):
        # Привязывает обработчики событий мыши
        if self.text_id:
            self.canvas.tag_unbind(self.text_id, "<Button-1>")
            self.canvas.tag_unbind(self.text_id, "<Double-Button-1>")
            self.canvas.tag_unbind(self.text_id, "<ButtonPress-3>")
            self.canvas.tag_unbind(self.text_id, "<B3-Motion>")
            self.canvas.tag_unbind(self.text_id, "<ButtonRelease-3>")
            
            self.canvas.tag_bind(self.text_id, "<Button-1>", self.on_click)
            self.canvas.tag_bind(self.text_id, "<Double-Button-1>", self.on_double_click)
            self.canvas.tag_bind(self.text_id, "<ButtonPress-3>", self.on_start_drag)
            self.canvas.tag_bind(self.text_id, "<B3-Motion>", self.on_drag_motion)
            self.canvas.tag_bind(self.text_id, "<ButtonRelease-3>", self.on_release_drag)
    
    def update_time(self):
        # Обновляет время на виджете
        if self.text_id:
            try:
                new_text = self.get_time_string()
                self.canvas.itemconfig(self.text_id, text=new_text)
            except tk.TclError:
                # Виджет уже удален
                return
        
        # Запланировать следующее обновление
        if self.update_id is not None:
            self.update_id = self.canvas.after(1000, self.update_time)
    
    def start_updating(self):
    # Запускает обновление времени
        if self.update_id is None:
            self.update_id = self.canvas.after(1000, self.update_time)
    
    def stop_updating(self):
        # Останавливает обновление времени
        if self.update_id:
            self.canvas.after_cancel(self.update_id)
            self.update_id = None
    
    def on_click(self, event):
        # Обработчик клика по виджету
        if self.section:
            self.section.on_section_click(event)
            return
        
        DraggableMixin.selected_element = self
    
    def on_double_click(self, event):
        # Двойной клик - настройка виджета
        if not DraggableMixin.engineer_mode:
            return
        
        if self.section:
            return
        
        # Создаем диалог настройки
        dialog = tk.Toplevel(self.canvas.master)
        dialog.title("Настройки часов")
        dialog.geometry("400x600")
        dialog.configure(bg="#333333")
        dialog.transient(self.canvas.master)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        # Центрируем диалог
        dialog.update_idletasks()
        x = self.canvas.master.winfo_x() + (self.canvas.master.winfo_width() - 400) // 2
        y = self.canvas.master.winfo_y() + (self.canvas.master.winfo_height() - 600) // 2
        dialog.geometry(f"+{x}+{y}")
        
        # Создаем Canvas с прокруткой
        main_canvas = tk.Canvas(dialog, bg="#333333", highlightthickness=0)
        main_canvas.pack(side="left", fill="both", expand=True)
        
        scrollbar = tk.Scrollbar(dialog, orient="vertical", command=main_canvas.yview)
        scrollbar.pack(side="right", fill="y")
        main_canvas.configure(yscrollcommand=scrollbar.set)
        
        # Внутренний фрейм для содержимого
        content_frame = tk.Frame(main_canvas, bg="#333333")
        main_canvas.create_window((0, 0), window=content_frame, anchor="nw", width=380)
        
        def configure_scroll(event):
            main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        
        content_frame.bind("<Configure>", configure_scroll)
        
        # Заголовок
        tk.Label(content_frame, text="Настройки часов", font=("Times New Roman", 18, "bold"),
                bg="#333333", fg="white").pack(pady=20)
        
        # Разделитель
        tk.Frame(content_frame, height=2, bg="#555555").pack(fill="x", padx=30, pady=5)
        
        # Размер шрифта
        label_frame = tk.Frame(content_frame, bg="#333333")
        label_frame.pack(fill="x", padx=40, pady=(15, 5))
        tk.Label(label_frame, text="Размер шрифта:", bg="#333333", fg="white",
                font=("Times New Roman", 13), anchor="w").pack(fill="x")
        
        spin_frame = tk.Frame(content_frame, bg="#333333")
        spin_frame.pack(pady=5)
        font_size_var = tk.IntVar(value=self.font_size)
        font_size_spin = tk.Spinbox(spin_frame, from_=8, to=48, textvariable=font_size_var,
                                     width=15, bg="#444444", fg="white",
                                     font=("Times New Roman", 13), relief="flat")
        font_size_spin.pack()
        
        # Показывать секунды
        seconds_frame = tk.Frame(content_frame, bg="#333333")
        seconds_frame.pack(fill="x", padx=40, pady=8)
        show_seconds_var = tk.BooleanVar(value=self.show_seconds)
        tk.Checkbutton(seconds_frame, text="Показывать секунды", variable=show_seconds_var,
                      bg="#333333", fg="white", selectcolor="#333333",
                      font=("Times New Roman", 13), anchor="w").pack(fill="x")
        
        # Показывать дату
        date_frame = tk.Frame(content_frame, bg="#333333")
        date_frame.pack(fill="x", padx=40, pady=8)
        show_date_var = tk.BooleanVar(value=self.show_date)
        tk.Checkbutton(date_frame, text="Показывать дату", variable=show_date_var,
                      bg="#333333", fg="white", selectcolor="#333333",
                      font=("Times New Roman", 13), anchor="w").pack(fill="x")
        
        # Цвет текста
        color_label_frame = tk.Frame(content_frame, bg="#333333")
        color_label_frame.pack(fill="x", padx=40, pady=(15, 5))
        tk.Label(color_label_frame, text="Цвет текста:", bg="#333333", fg="white",
                font=("Times New Roman", 13), anchor="w").pack(fill="x")
        
        color_frame = tk.Frame(content_frame, bg="#333333")
        color_frame.pack(pady=5)
        color_var = tk.StringVar(value=self.text_color)
        colors = ["white", "red", "green", "yellow", "cyan", "orange", "lime", "pink", "lightblue", "gold", "silver", "magenta", "coral"]
        color_combo = ttk.Combobox(color_frame, textvariable=color_var, values=colors,
                                    width=20, font=("Times New Roman", 13))
        color_combo.pack()
        
        # Предпросмотр
        preview_frame = tk.Frame(content_frame, bg="#333333", relief="sunken", bd=2)
        preview_frame.pack(pady=20, padx=40, fill="x")
        
        tk.Label(preview_frame, text="Предпросмотр:", bg="#333333", fg="white",
                font=("Times New Roman", 12)).pack(pady=(10, 5))
        
        preview_text = tk.Label(preview_frame, text="12:34:56\n01.01.2024",
                                bg="#333333", fg=self.text_color,
                                font=("Times New Roman", 16, "bold"))
        preview_text.pack(pady=10)
        
        def update_preview(*args):
            preview_text.config(fg=color_var.get())
        
        color_var.trace('w', update_preview)
        
        # Разделитель
        tk.Frame(content_frame, height=2, bg="#555555").pack(fill="x", padx=30, pady=15)
        
        # Кнопки
        btn_frame = tk.Frame(content_frame, bg="#333333")
        btn_frame.pack(pady=25)
        
        def apply_settings():
            self.font_size = font_size_var.get()
            self.show_seconds = show_seconds_var.get()
            self.show_date = show_date_var.get()
            self.text_color = color_var.get()
            self.redraw()
            dialog.destroy()
        
        def cancel():
            dialog.destroy()
        
        tk.Button(btn_frame, text="Применить", command=apply_settings,
                 bg="#444444", fg="white", padx=30, pady=8,
                 font=("Times New Roman", 13, "bold"), relief="flat").pack(side="left", padx=15)
        
        tk.Button(btn_frame, text="Отмена", command=cancel,
                 bg="#444444", fg="white", padx=30, pady=8,
                 font=("Times New Roman", 13, "bold"), relief="flat").pack(side="left", padx=15)
        
        # Обновляем предпросмотр при изменении настроек
        def update_preview_full(*args):
            preview_text.config(fg=color_var.get())
            # Обновляем текст предпросмотра в зависимости от настроек
            if show_seconds_var.get():
                time_str = "12:34:56"
            else:
                time_str = "12:34"
            if show_date_var.get():
                preview_text.config(text=f"{time_str}\n01.01.2024")
            else:
                preview_text.config(text=time_str)
            preview_text.config(font=("Times New Roman", font_size_var.get(), "bold"))
        
        font_size_var.trace('w', lambda *args: update_preview_full())
        show_seconds_var.trace('w', lambda *args: update_preview_full())
        show_date_var.trace('w', lambda *args: update_preview_full())
    
    def redraw(self):
        # Перерисовывает виджет
        self.delete()
        self.draw()
        self.enable_drag()
        # Перезапускаем обновление
        self.stop_updating()
        self.start_updating()
    
    def delete(self):
        # Удаляет виджет с canvas
        self.stop_updating()
        for item_id in self.line_ids:
            try:
                self.canvas.delete(item_id)
            except:
                pass
        self.line_ids.clear()
        self.text_id = None
    
    def move_by(self, dx, dy):
        # Перемещает виджет
        self.x += dx
        self.y += dy
        
        for item_id in self.line_ids:
            try:
                self.canvas.move(item_id, dx, dy)
            except:
                pass
    
    def get_visual_center(self):
        # Возвращает визуальный центр
        return (self.x, self.y)
    
    def to_dict(self):
        # Сериализация для сохранения
        return {
            "class_name": "ClockWidget",
            "x": self.x,
            "y": self.y,
            "font_size": self.font_size,
            "show_seconds": self.show_seconds,
            "show_date": self.show_date,
            "text_color": self.text_color
        }