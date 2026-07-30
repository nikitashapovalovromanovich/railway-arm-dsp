import tkinter as tk
from tkinter import simpledialog
from draggable import DraggableMixin
from typing import List, Dict, Optional


class SingleSignal(DraggableMixin):
    
    def __init__(self, canvas, x, y, mirrored=False, color="red", name="", show_name=False, text_x=None, text_y=None):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.mirrored = mirrored
        self.line_ids = []
        self.lamps = []  # Для совместимости с DoubleSignal
        self.colors = ["red", "yellow", "green", "white", "blue", "black"]
        self.current_color_index = self.colors.index(color) if color in self.colors else 0
        self.current_color = self.colors[self.current_color_index]
        self.color_state = 0
        self.section = None
        self.name = name
        self.show_name = show_name
        self.text_id = None
        self.text_x = text_x
        self.text_y = text_y
        self.text_dragging = False
        self.lamp = None  # Для хранения ID лампы
        
        self.draw()
        self.enable_drag()
        
    def draw(self):
        bar_color = "white"
        size_multiplier = 1.3
        lamp_radius = 7 * size_multiplier
        
        self.lamp = self.canvas.create_oval(
            self.x - lamp_radius, self.y - lamp_radius,
            self.x + lamp_radius, self.y + lamp_radius,
            fill=self.current_color, outline=bar_color, width=2,
            tags="signal"
        )
        self.line_ids.append(self.lamp)
        self.lamps.append(self.lamp)

        if self.mirrored:
            bar_x = self.x + lamp_radius + 1
            default_text_x = bar_x + 15
        else:
            bar_x = self.x - lamp_radius - 1
            default_text_x = bar_x - 15

        bar_height = 7 * size_multiplier
        self.bar = self.canvas.create_line(
            bar_x, self.y - bar_height,
            bar_x, self.y + bar_height,
            width=3, fill=bar_color,
            tags="signal"
        )
        self.line_ids.append(self.bar)
        
        if self.show_name and self.name:
            if self.text_x is not None and self.text_y is not None:
                text_x_final = self.text_x
                text_y_final = self.text_y
            else:
                text_x_final = default_text_x
                text_y_final = self.y
            
            self.text_id = self.canvas.create_text(
                text_x_final, text_y_final,
                text=self.name,
                fill="white",
                font=("Arial", 10, "bold"),
                anchor="center",
                tags="signal_text"
            )
            self.line_ids.append(self.text_id)
            
            self.canvas.tag_bind(self.text_id, "<ButtonPress-3>", self.on_text_drag_start)
            self.canvas.tag_bind(self.text_id, "<B3-Motion>", self.on_text_drag_motion)
            self.canvas.tag_bind(self.text_id, "<ButtonRelease-3>", self.on_text_drag_release)
        
        self.bind_events()
    
    def on_text_drag_start(self, event):
        if not DraggableMixin.engineer_mode:
            return
        self.text_dragging = True
        self.text_drag_data = {"x": event.x, "y": event.y}
        self.canvas.config(cursor="fleur")
        return "break"
    
    def on_text_drag_motion(self, event):
        if not DraggableMixin.engineer_mode or not self.text_dragging:
            return
        
        dx = event.x - self.text_drag_data["x"]
        dy = event.y - self.text_drag_data["y"]
        
        if self.text_id:
            self.canvas.move(self.text_id, dx, dy)
            coords = self.canvas.coords(self.text_id)
            if coords:
                self.text_x = coords[0]
                self.text_y = coords[1]
        
        self.text_drag_data["x"] = event.x
        self.text_drag_data["y"] = event.y
        return "break"
    
    def on_text_drag_release(self, event):
        self.text_dragging = False
        self.canvas.config(cursor="")
        
        if self.text_id:
            coords = self.canvas.coords(self.text_id)
            if coords:
                self.text_x = coords[0]
                self.text_y = coords[1]
        
        DraggableMixin.selected_element = self
        return "break"
    
    def move_text_by(self, dx, dy):
        if self.text_id and self.show_name:
            self.canvas.move(self.text_id, dx, dy)
            coords = self.canvas.coords(self.text_id)
            if coords:
                self.text_x = coords[0]
                self.text_y = coords[1]
        
    def bind_events(self):
        for item_id in self.line_ids:
            self.canvas.tag_unbind(item_id, "<Button-1>")
            self.canvas.tag_unbind(item_id, "<Double-Button-1>")
            self.canvas.tag_unbind(item_id, "<ButtonPress-3>")
            
            self.canvas.tag_bind(item_id, "<Button-1>", self.on_click)
            self.canvas.tag_bind(item_id, "<Double-Button-1>", self.on_double_click)
            self.canvas.tag_bind(item_id, "<ButtonPress-3>", self.on_right_click)

    def on_click(self, event):
        if self.section:
            self.section.on_section_click(event)
            return
        
        DraggableMixin.selected_element = self

    def on_double_click(self, event):
        if not DraggableMixin.engineer_mode:
            return
            
        if self.section:
            return
            
        new_name = simpledialog.askstring(
            "Изменить название", 
            "Введите новое имя светофора:\n(оставьте пустым, чтобы скрыть название)", 
            initialvalue=self.name if self.show_name else ""
        )
        
        if new_name is not None:
            if new_name == "":
                self.show_name = False
                self.name = ""
            else:
                self.show_name = True
                self.name = new_name
            self.text_x = None
            self.text_y = None
            self.redraw()

    def on_right_click(self, event):
        
        if self.section:
            return
        
        # Получаем имя сигнала
        signal_name = self.get_signal_name()
        if not signal_name:
            return
        
        # Показываем контекстное меню
        from config import _ui_manager_ref
        if _ui_manager_ref and hasattr(_ui_manager_ref, 'show_signal_context_menu'):
            _ui_manager_ref.show_signal_context_menu(event, signal_name)

    def get_signal_name(self) -> str:
       
        if self.show_name and self.name:
            return self.name
        
        # Пытаемся определить по привязке
        from config import _ui_manager_ref
        if _ui_manager_ref:
            ui = _ui_manager_ref
            # Проверяем привязки поездных сигналов
            for btn, sig in ui.train_signal_bindings.items():
                if sig == self:
                    return btn
            # Проверяем привязки маневровых сигналов
            for btn, sig in ui.shunting_signal_bindings.items():
                if sig == self:
                    return btn
            # Проверяем привязки пригласительных
            for btn, sig in ui.invite_signal_bindings.items():
                if sig == self:
                    return btn
        
        return ""

    def rename(self, event):
        self.on_double_click(event)

    def redraw(self):
        self.delete()
        self.draw()
        self.enable_drag()
        self.bind_events()

    def delete(self):
        for item_id in self.line_ids:
            self.canvas.delete(item_id)
        self.line_ids.clear()
        self.lamps.clear()
        if self.text_id:
            self.canvas.delete(self.text_id)
            self.text_id = None
        self.lamp = None

    def move_by(self, dx, dy):
        self.x += dx
        self.y += dy
        for line_id in self.line_ids:
            self.canvas.move(line_id, dx, dy)
        if self.text_id:
            self.canvas.move(self.text_id, dx, dy)
            coords = self.canvas.coords(self.text_id)
            if coords:
                self.text_x = coords[0]
                self.text_y = coords[1]

    def to_dict(self):
        return {
            "class_name": "SingleSignal",
            "x": self.x,
            "y": self.y,
            "mirrored": self.mirrored,
            "color": self.current_color,
            "name": self.name,
            "show_name": self.show_name,
            "text_x": self.text_x,
            "text_y": self.text_y
        }


class DoubleSignal(DraggableMixin):
    
    def __init__(self, canvas, x, y, mirrored=False, color="red", name="", show_name=False, text_x=None, text_y=None):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.mirrored = mirrored
        self.line_ids = []
        self.lamps = []
        self.colors = ["red", "yellow", "green", "white", "blue", "black"]
        self.current_color_index = self.colors.index(color) if color in self.colors else 0
        self.current_color = self.colors[self.current_color_index]
        self.color_state = 0
        self.section = None
        self.name = name
        self.show_name = show_name
        self.text_id = None
        self.text_x = text_x
        self.text_y = text_y
        self.text_dragging = False
        
        self.draw()
        self.enable_drag()
        
    def draw(self):
        bar_color = "white"
        size_multiplier = 1.3
        lamp_radius = 7 * size_multiplier
        lamp_spacing = 14 * size_multiplier
        
        if self.mirrored:
            lamp1_coords = [
                self.x + lamp_radius, self.y - lamp_radius,
                self.x + lamp_radius + lamp_spacing, self.y + lamp_radius
            ]
            lamp2_coords = [
                self.x - lamp_radius, self.y - lamp_radius,
                self.x + lamp_radius, self.y + lamp_radius
            ]
            bar_x = self.x + lamp_radius + lamp_spacing + lamp_radius
            connector_x1 = bar_x
            connector_x2 = self.x + lamp_radius + lamp_spacing
            default_text_x = bar_x + 15
        else:
            lamp1_coords = [
                self.x - lamp_radius - lamp_spacing, self.y - lamp_radius,
                self.x - lamp_radius, self.y + lamp_radius
            ]
            lamp2_coords = [
                self.x - lamp_radius, self.y - lamp_radius,
                self.x + lamp_radius, self.y + lamp_radius
            ]
            bar_x = self.x - lamp_radius - lamp_spacing - lamp_radius
            connector_x1 = bar_x
            connector_x2 = self.x - lamp_radius - lamp_spacing
            default_text_x = bar_x - 15

        # lamp1 — дальний от палочки — всегда чёрный (кроме пригласительного мигания)
        lamp1 = self.canvas.create_oval(*lamp1_coords, fill="black", outline=bar_color, width=2, tags="signal")
        self.line_ids.append(lamp1)
        self.lamps.append(lamp1)
        
        # lamp2 — ближний к палочке — основной цветной (красный/зелёный)
        lamp2 = self.canvas.create_oval(*lamp2_coords, fill=self.current_color, outline=bar_color, width=2, tags="signal")
        self.line_ids.append(lamp2)
        self.lamps.append(lamp2)

        bar_height = 7 * size_multiplier
        bar = self.canvas.create_line(bar_x, self.y - bar_height, bar_x, self.y + bar_height, width=3, fill=bar_color, tags="signal")
        self.line_ids.append(bar)

        connector = self.canvas.create_line(connector_x1, self.y, connector_x2, self.y, width=3, fill=bar_color, tags="signal")
        self.line_ids.append(connector)
        
        if self.show_name and self.name:
            if self.text_x is not None and self.text_y is not None:
                text_x_final = self.text_x
                text_y_final = self.text_y
            else:
                text_x_final = default_text_x
                text_y_final = self.y
            
            self.text_id = self.canvas.create_text(
                text_x_final, text_y_final,
                text=self.name,
                fill="white",
                font=("Arial", 10, "bold"),
                anchor="center",
                tags="signal_text"
            )
            self.line_ids.append(self.text_id)
            
            self.canvas.tag_bind(self.text_id, "<ButtonPress-3>", self.on_text_drag_start)
            self.canvas.tag_bind(self.text_id, "<B3-Motion>", self.on_text_drag_motion)
            self.canvas.tag_bind(self.text_id, "<ButtonRelease-3>", self.on_text_drag_release)
        
        self.bind_events()
    
    def on_text_drag_start(self, event):
        if not DraggableMixin.engineer_mode:
            return
        self.text_dragging = True
        self.text_drag_data = {"x": event.x, "y": event.y}
        self.canvas.config(cursor="fleur")
        return "break"
    
    def on_text_drag_motion(self, event):
        if not DraggableMixin.engineer_mode or not self.text_dragging:
            return
        
        dx = event.x - self.text_drag_data["x"]
        dy = event.y - self.text_drag_data["y"]
        
        if self.text_id:
            self.canvas.move(self.text_id, dx, dy)
            coords = self.canvas.coords(self.text_id)
            if coords:
                self.text_x = coords[0]
                self.text_y = coords[1]
        
        self.text_drag_data["x"] = event.x
        self.text_drag_data["y"] = event.y
        return "break"
    
    def on_text_drag_release(self, event):
        self.text_dragging = False
        self.canvas.config(cursor="")
        
        if self.text_id:
            coords = self.canvas.coords(self.text_id)
            if coords:
                self.text_x = coords[0]
                self.text_y = coords[1]
        
        DraggableMixin.selected_element = self
        return "break"
    
    def move_text_by(self, dx, dy):
        if self.text_id and self.show_name:
            self.canvas.move(self.text_id, dx, dy)
            coords = self.canvas.coords(self.text_id)
            if coords:
                self.text_x = coords[0]
                self.text_y = coords[1]
        
    def bind_events(self):
        for item_id in self.line_ids:
            self.canvas.tag_unbind(item_id, "<Button-1>")
            self.canvas.tag_unbind(item_id, "<Double-Button-1>")
            self.canvas.tag_unbind(item_id, "<ButtonPress-3>")
            
            self.canvas.tag_bind(item_id, "<Button-1>", self.on_click)
            self.canvas.tag_bind(item_id, "<Double-Button-1>", self.on_double_click)
            self.canvas.tag_bind(item_id, "<ButtonPress-3>", self.on_right_click)

    def on_click(self, event):
        if self.section:
            self.section.on_section_click(event)
            return
        
        DraggableMixin.selected_element = self

    def on_double_click(self, event):
        if not DraggableMixin.engineer_mode:
            return
            
        if self.section:
            return
            
        new_name = simpledialog.askstring(
            "Изменить название", 
            "Введите новое имя светофора:\n(оставьте пустым, чтобы скрыть название)", 
            initialvalue=self.name if self.show_name else ""
        )
        
        if new_name is not None:
            if new_name == "":
                self.show_name = False
                self.name = ""
            else:
                self.show_name = True
                self.name = new_name
            self.text_x = None
            self.text_y = None
            self.redraw()

    def on_right_click(self, event):
        if self.section:
            return
        
        # Получаем имя сигнала
        signal_name = self.get_signal_name()
        if not signal_name:
            return
        
        # Показываем контекстное меню
        from config import _ui_manager_ref
        if _ui_manager_ref and hasattr(_ui_manager_ref, 'show_signal_context_menu'):
            _ui_manager_ref.show_signal_context_menu(event, signal_name)

    def get_signal_name(self) -> str:
        
        if self.show_name and self.name:
            return self.name
        
        # Пытаемся определить по привязке
        from config import _ui_manager_ref
        if _ui_manager_ref:
            ui = _ui_manager_ref
            # Проверяем привязки поездных сигналов
            for btn, sig in ui.train_signal_bindings.items():
                if sig == self:
                    return btn
            # Проверяем привязки маневровых сигналов
            for btn, sig in ui.shunting_signal_bindings.items():
                if sig == self:
                    return btn
            # Проверяем привязки пригласительных
            for btn, sig in ui.invite_signal_bindings.items():
                if sig == self:
                    return btn
        
        return ""

    def rename(self, event):
        self.on_double_click(event)

    def redraw(self):
        self.delete()
        self.draw()
        self.enable_drag()
        self.bind_events()

    def delete(self):
        for item_id in self.line_ids:
            self.canvas.delete(item_id)
        self.line_ids.clear()
        self.lamps.clear()
        if self.text_id:
            self.canvas.delete(self.text_id)
            self.text_id = None

    def move_by(self, dx, dy):
        self.x += dx
        self.y += dy
        for line_id in self.line_ids:
            self.canvas.move(line_id, dx, dy)
        if self.text_id:
            self.canvas.move(self.text_id, dx, dy)
            coords = self.canvas.coords(self.text_id)
            if coords:
                self.text_x = coords[0]
                self.text_y = coords[1]

    def to_dict(self):
        return {
            "class_name": "DoubleSignal",
            "x": self.x,
            "y": self.y,
            "mirrored": self.mirrored,
            "color": self.current_color,
            "name": self.name,
            "show_name": self.show_name,
            "text_x": self.text_x,
            "text_y": self.text_y
        }


class SingleSignalMirrored(SingleSignal):
    
    def __init__(self, canvas, x, y, mirrored=True, color="red", name="", show_name=False, text_x=None, text_y=None):
        super().__init__(canvas, x, y, mirrored, color, name, show_name, text_x, text_y)
    
    def to_dict(self):
        return {
            "class_name": "SingleSignalMirrored",
            "x": self.x,
            "y": self.y,
            "mirrored": self.mirrored,
            "color": self.current_color,
            "name": self.name,
            "show_name": self.show_name,
            "text_x": self.text_x,
            "text_y": self.text_y
        }


class DoubleSignalMirrored(DoubleSignal):
    
    
    def __init__(self, canvas, x, y, mirrored=True, color="red", name="", show_name=False, text_x=None, text_y=None):
        super().__init__(canvas, x, y, mirrored, color, name, show_name, text_x, text_y)
    
    def to_dict(self):
        return {
            "class_name": "DoubleSignalMirrored",
            "x": self.x,
            "y": self.y,
            "mirrored": self.mirrored,
            "color": self.current_color,
            "name": self.name,
            "show_name": self.show_name,
            "text_x": self.text_x,
            "text_y": self.text_y
        }