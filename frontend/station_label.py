import tkinter as tk
from tkinter import simpledialog
from draggable import DraggableMixin
from config import root

class StationLabel(DraggableMixin):
    
    def __init__(self, canvas, x, y, text="Станция", font_size=24, padding_x=20, padding_y=10):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.text = text
        self.font_size = font_size
        self.padding_x = padding_x
        self.padding_y = padding_y
        self.outline_color = "red"
        self.fill_color = ""
        self.text_color = "white"
        self.border_width = 3
        
        # ID элементов на canvas
        self.rect_id = None
        self.text_id = None
        
        # Список ID всех элементов на canvas (для DraggableMixin и Section)
        self.line_ids = []
        
        self.section = None  # Секция, к которой принадлежит (если есть)
        
        # Рисуем элемент
        self.draw()
        
        # Включаем возможность перетаскивания
        self.enable_drag()
    
    def get_text_dimensions(self):
        # Получает размеры текста для создания временного текста на canvas
        # Создаём временный текст для измерения
        temp_text = self.canvas.create_text(
            0, 0, 
            text=self.text, 
            font=("Times New Roman", self.font_size, "bold"),
            anchor="nw"
        )
        bbox = self.canvas.bbox(temp_text)
        self.canvas.delete(temp_text)
        
        if bbox:
            width = bbox[2] - bbox[0]
            height = bbox[3] - bbox[1]
        else:
            # Значения по умолчанию, если измерение не удалось
            width = len(self.text) * self.font_size * 0.6
            height = self.font_size * 1.2
        
        return width, height
    
    def draw(self):
        # Отрисовывает прямоугольник с текстом
        # Получаем размеры текста
        text_width, text_height = self.get_text_dimensions()
        
        # Вычисляем размеры прямоугольника с учётом отступов
        rect_width = text_width + self.padding_x * 2
        rect_height = text_height + self.padding_y * 2
        
        # Координаты прямоугольника (центр в self.x, self.y)
        x1 = self.x - rect_width / 2
        y1 = self.y - rect_height / 2
        x2 = self.x + rect_width / 2
        y2 = self.y + rect_height / 2
        
        # Рисуем прямоугольник с толстой красной рамкой
        self.rect_id = self.canvas.create_rectangle(
            x1, y1, x2, y2,
            outline=self.outline_color,
            fill=self.fill_color,
            width=self.border_width
        )
        self.line_ids.append(self.rect_id)
        
        # Рисуем текст по центру
        self.text_id = self.canvas.create_text(
            self.x, self.y,
            text=self.text,
            fill=self.text_color,
            font=("Arial", self.font_size, "bold"),
            anchor="center"
        )
        self.line_ids.append(self.text_id)
        
        # Привязываем обработчики событий
        self.bind_events()
    
    def bind_events(self):
        # Привязывает обработчики событий мыши
        for item_id in [self.rect_id, self.text_id]:
            if item_id:
                self.canvas.tag_unbind(item_id, "<Button-1>")
                self.canvas.tag_unbind(item_id, "<Double-Button-1>")
                self.canvas.tag_unbind(item_id, "<ButtonPress-3>")
                self.canvas.tag_unbind(item_id, "<B3-Motion>")
                self.canvas.tag_unbind(item_id, "<ButtonRelease-3>")
                
                self.canvas.tag_bind(item_id, "<Button-1>", self.on_click)
                self.canvas.tag_bind(item_id, "<Double-Button-1>", self.on_double_click)
                self.canvas.tag_bind(item_id, "<ButtonPress-3>", self.on_start_drag)
                self.canvas.tag_bind(item_id, "<B3-Motion>", self.on_drag_motion)
                self.canvas.tag_bind(item_id, "<ButtonRelease-3>", self.on_release_drag)
    
    def on_click(self, event):
        # Обработчик клика по станции
        if self.section:
            self.section.on_section_click(event)
            return
        
        # При клике просто выделяем элемент
        DraggableMixin.selected_element = self
    
    def on_double_click(self, event):
        # Двойной клик - редактирование названия станции
        if not DraggableMixin.engineer_mode:
            return
        
        if self.section:
            return
        
        # Запрашиваем новое название
        new_text = simpledialog.askstring(
            "Редактирование станции",
            "Введите название станции:",
            initialvalue=self.text
        )
        
        if new_text is not None and new_text.strip():
            self.text = new_text.strip()
            self.redraw()
    
    def redraw(self):
        # Перерисовывает элемент (после изменения текста)
        self.delete()
        self.draw()
        self.enable_drag()
    
    def delete(self):
        # Удаляет элемент с canvas
        for item_id in self.line_ids:
            self.canvas.delete(item_id)
        self.line_ids.clear()
        self.rect_id = None
        self.text_id = None
    
    def move_by(self, dx, dy):
        # Перемещает элемент на указанное смещение
        self.x += dx
        self.y += dy
        
        for item_id in self.line_ids:
            self.canvas.move(item_id, dx, dy)
    
    def get_visual_center(self):
        # Возвращает визуальный центр элемента
        return (self.x, self.y)
    
    def to_dict(self):
        # Сериализация объекта в словарь для сохранения
        return {
            "class_name": "StationLabel",
            "x": self.x,
            "y": self.y,
            "text": self.text,
            "font_size": self.font_size,
            "padding_x": self.padding_x,
            "padding_y": self.padding_y
        }