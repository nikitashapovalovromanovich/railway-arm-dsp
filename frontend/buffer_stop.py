import tkinter as tk
from tkinter import simpledialog
from draggable import DraggableMixin


class BufferStop(DraggableMixin):
    def __init__(self, canvas: tk.Canvas, x: int, y: int, direction="left", 
                 length=150, line_width=8, name="Тупик", show_name=True):
        
        self.canvas = canvas
        self.x = x
        self.y = y
        self.direction = direction
        self.line_width = line_width  # Толщина для вертикальной линии и усиков 
        self.main_line_width = 10     # Толщина основной горизонтальной линии 
        self.length = max(150, min(length, 800))
        self.elements = []
        self.line_ids = []
        self.text_id = None
        self.name = name
        self.show_name = show_name
        self.section = None
        
        self._create_buffer_stop()
        self.enable_drag()

    def _create_buffer_stop(self):
        color = "#D3D3D3"

        tag = f"buffer_stop_{self.x}_{self.y}"
        self.tag = tag
        main_line_length = self.length
        vertical_line_length = 12
        tick_length = 25

        if self.direction == "right":
            horizontal_shift = main_line_length
            tick_multiplier = 1
        else:
            horizontal_shift = -main_line_length
            tick_multiplier = -1

        # Основная горизонтальная линия 
        line = self.canvas.create_line(
            self.x, self.y,
            self.x + horizontal_shift, self.y,
            fill=color, width=self.main_line_width,
            tags=(tag, "buffer_stop", "editable"),
            capstyle=tk.BUTT
        )
        self.elements.append(line)
        self.line_ids.append(line)

        # Вертикальная линия упора
        vertical = self.canvas.create_line(
            self.x + horizontal_shift,
            self.y - vertical_line_length,
            self.x + horizontal_shift,
            self.y + vertical_line_length,
            fill=color, width=self.line_width,
            tags=(tag, "buffer_stop", "editable"),
            capstyle=tk.BUTT
        )
        self.elements.append(vertical)
        self.line_ids.append(vertical)

        # Верхняя горизонтальная перекладина 
        top_bar = self.canvas.create_line(
            self.x + horizontal_shift,
            self.y - vertical_line_length,
            self.x + horizontal_shift + tick_multiplier * tick_length,
            self.y - vertical_line_length,
            fill=color, width=self.line_width,
            tags=(tag, "buffer_stop", "editable"),
            capstyle=tk.BUTT
        )
        self.elements.append(top_bar)
        self.line_ids.append(top_bar)

        # Нижняя горизонтальная перекладина 
        bottom_bar = self.canvas.create_line(
            self.x + horizontal_shift,
            self.y + vertical_line_length,
            self.x + horizontal_shift + tick_multiplier * tick_length,
            self.y + vertical_line_length,
            fill=color, width=self.line_width,
            tags=(tag, "buffer_stop", "editable"),
            capstyle=tk.BUTT
        )
        self.elements.append(bottom_bar)
        self.line_ids.append(bottom_bar)
        
        # Название
        if self.show_name and self.name:
            if self.direction == "right":
                text_x = self.x + self.length / 2
            else:
                text_x = self.x - self.length / 2
            self.text_id = self.canvas.create_text(
                text_x, self.y - 20,
                text=self.name,
                fill="white",
                font=("Arial", 10, "bold"),
                anchor="center"
            )
            self.elements.append(self.text_id)
            self.line_ids.append(self.text_id)
        
        for item_id in self.line_ids:
            if item_id:
                self.canvas.tag_bind(item_id, "<Button-1>", self.on_click)
                self.canvas.tag_bind(item_id, "<Double-Button-1>", self.rename)
                self.canvas.tag_bind(item_id, "<ButtonPress-3>", self.on_start_drag)
                self.canvas.tag_bind(item_id, "<B3-Motion>", self.on_drag_motion)
                self.canvas.tag_bind(item_id, "<ButtonRelease-3>", self.on_release_drag)

    def on_click(self, event):
        if self.section:
            self.section.on_section_click(event)
            return
        DraggableMixin.selected_element = self

    def rename(self, event):
        if not DraggableMixin.engineer_mode:
            return
        if self.section:
            return
        new_name = simpledialog.askstring(
            "Изменить название",
            "Введите новое имя тупика:\n(оставьте пустым, чтобы скрыть название)",
            initialvalue=self.name if self.show_name else ""
        )
        if new_name is not None:
            if new_name == "":
                self.show_name = False
                self.name = ""
            else:
                self.show_name = True
                self.name = new_name
            self.redraw()

    def redraw(self):
        self.delete()
        self._create_buffer_stop()
        self.enable_drag()

    def move(self, dx, dy):
        self.x += dx
        self.y += dy
        for element in self.elements:
            self.canvas.move(element, dx, dy)

    def move_by(self, dx, dy):
        self.move(dx, dy)

    def delete(self):
        for el in self.elements[:]:
            try:
                self.canvas.delete(el)
            except tk.TclError:
                pass
        self.elements.clear()
        self.line_ids.clear()
        self.text_id = None

    def rotate(self):
        self.direction = "right" if self.direction == "left" else "left"
        self.delete()
        self._create_buffer_stop()
        self.enable_drag()

    def get_visual_center(self):
        return (self.x, self.y)

    def to_dict(self):
        return {
            "class_name": "BufferStop",
            "x": self.x,
            "y": self.y,
            "direction": self.direction,
            "length": self.length,
            "line_width": self.line_width,
            "name": self.name,
            "show_name": self.show_name
        }


class BufferStopMirrored(BufferStop):
    # Зеркальный тупик - направлен вправо
    def __init__(self, canvas: tk.Canvas, x: int, y: int,
                 length=150, line_width=8, name="Тупик зерк", show_name=True):
        # Если direction передан в kwargs, удаляем его
        super().__init__(canvas, x, y, direction="right", 
                        length=length, line_width=line_width, 
                        name=name, show_name=show_name)
    
    def to_dict(self):
        return {
            "class_name": "BufferStopMirrored",
            "x": self.x,
            "y": self.y,
            "direction": self.direction,
            "length": self.length,
            "line_width": self.line_width,
            "name": self.name,
            "show_name": self.show_name
        }