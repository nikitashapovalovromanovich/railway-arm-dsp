import tkinter as tk
from tkinter import simpledialog
from draggable import DraggableMixin


class TextLabel(DraggableMixin):
    
    def __init__(self, canvas, x, y, text="Текст", font_size=20, text_color="white"):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.text = text
        self.font_size = font_size
        self.text_color = text_color
        
        self.text_id = None
        self.line_ids = []  # Для совместимости с DraggableMixin
        self.section = None
        
        self.draw()
        self.enable_drag()
    
    def draw(self):
        # Отрисовывает текст на canvas
        self.text_id = self.canvas.create_text(
            self.x, self.y,
            text=self.text,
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
            self.canvas.tag_bind(self.text_id, "<Button-1>", self.on_click)
            self.canvas.tag_bind(self.text_id, "<Double-Button-1>", self.on_double_click)
            self.canvas.tag_bind(self.text_id, "<ButtonPress-3>", self.on_start_drag)
            self.canvas.tag_bind(self.text_id, "<B3-Motion>", self.on_drag_motion)
            self.canvas.tag_bind(self.text_id, "<ButtonRelease-3>", self.on_release_drag)
    
    def on_click(self, event):
        # Обработчик клика по тексту
        if self.section:
            self.section.on_section_click(event)
            return
        
        DraggableMixin.selected_element = self
    
    def on_double_click(self, event):
        # Двойной клик - редактирование текста
        if not DraggableMixin.engineer_mode:
            return
        
        if self.section:
            return
        
        # Запрашиваем новый текст
        new_text = simpledialog.askstring(
            "Редактирование текста",
            "Введите новый текст:",
            initialvalue=self.text
        )
        
        if new_text is not None and new_text.strip():
            self.text = new_text.strip()
            self.redraw()
    
    def redraw(self):
        # Перерисовывает текст
        self.delete()
        self.draw()
        self.enable_drag()
    
    def delete(self):
        # Удаляет текст с canvas
        if self.text_id:
            try:
                self.canvas.delete(self.text_id)
            except:
                pass
        self.text_id = None
        self.line_ids.clear()
    
    def move_by(self, dx, dy):
        # Перемещает текст на указанное смещение
        self.x += dx
        self.y += dy
        
        if self.text_id:
            try:
                self.canvas.move(self.text_id, dx, dy)
            except:
                pass
    
    def get_visual_center(self):
        # Возвращает визуальный центр элемента
        return (self.x, self.y)
    
    def to_dict(self):
        # Сериализация объекта в словарь для сохранения
        return {
            "class_name": "TextLabel",
            "x": self.x,
            "y": self.y,
            "text": self.text,
            "font_size": self.font_size,
            "text_color": self.text_color
        }