import tkinter as tk
from tkinter import simpledialog
from draggable import DraggableMixin


class PathElement(DraggableMixin):
    def __init__(self, canvas, x, y, length=150, name="Путь 1", show_name=True,
                 width=8, outline_color="white", fill_color="black",
                 flip_horizontal=False, flip_vertical=False):

        self.canvas = canvas
        self.x = x
        self.y = y
        self.length = max(150, min(length, 800))
        self.width = width
        self.name = name
        self.outline_color = outline_color
        self.fill_color = fill_color
        self.line_ids = []
        self.text_id = None
        self.color_state = 0
        self.show_name = show_name
        self.section = None
        
        self.flip_horizontal = flip_horizontal
        self.flip_vertical = flip_vertical

        self.draw()
        self.enable_drag()

    def draw(self):
        offset = 1.5
        x0, y0 = self.x - self.length / 2, self.y
        x1, y1 = self.x + self.length / 2, self.y

        outline_id = self.canvas.create_line(
            x0 - offset, y0, x1 + offset, y1, width=self.width + 2, fill=self.outline_color)
        self.line_ids.append(outline_id)
        
        fill_id = self.canvas.create_line(
            x0, y0, x1, y1, width=self.width, fill=self.fill_color)
        self.line_ids.append(fill_id)

        if self.show_name and self.name:
            self.text_id = self.canvas.create_text(
                self.x, self.y - 15, text=self.name, fill="white", font=("Arial", 10, "bold"))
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
        
        # Только выделение - цвет НЕ меняется!
        DraggableMixin.selected_element = self

    def rename(self, event):
        if not DraggableMixin.engineer_mode:
            return
        
        new_name = simpledialog.askstring(
            "Изменить название",
            "Введите новое имя пути:\n(оставьте пустым, чтобы скрыть название)",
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
        self.draw()
        self.enable_drag()

    def delete(self):
        for item in self.line_ids:
            try:
                self.canvas.delete(item)
            except:
                pass
        self.line_ids.clear()
        self.text_id = None

    def move_by(self, dx, dy):
        self.x += dx
        self.y += dy
        
        for item_id in self.line_ids:
            self.canvas.move(item_id, dx, dy)

    def to_dict(self):
        return {
            "class_name": "PathElement",
            "x": self.x,
            "y": self.y,
            "length": self.length,
            "width": self.width,
            "name": self.name,
            "show_name": self.show_name,
            "outline_color": self.outline_color,
            "fill_color": self.fill_color,
            "flip_horizontal": self.flip_horizontal,
            "flip_vertical": self.flip_vertical
        }


