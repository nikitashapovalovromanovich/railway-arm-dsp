import tkinter as tk
import math
from tkinter import simpledialog
from draggable import DraggableMixin
from config import COLOR_CYCLE

class BaseArrow(DraggableMixin):
    def __init__(self, canvas, x, y, flip_horizontal=False, flip_vertical=False,
                 length=50, width=8, outline_color="white", fill_color="black",
                 hide_line=False, name="", show_name=False, text_x=None, text_y=None):

        self.canvas = canvas
        self.x = x
        self.y = y
        self.length = length
        self.width = width
        self.flip_horizontal = flip_horizontal
        self.flip_vertical = flip_vertical
        self.outline_color = outline_color
        self.fill_color = fill_color
        self.color_state = 0
        self.line_ids = []
        self.tip_ids = []
        self.current_position = "plus"
        self.section = None
        self.is_blinking = False
        self.blink_after_id = None
        self.arrow_type = None
        self.minus_animation_id = None
        self.plus_animation_id = None
        self.minus_animation_active = False
        self.plus_animation_active = False
        
        self.hide_line = hide_line
        
        self.name = name
        self.show_name = show_name
        self.text_id = None
        self.text_x = text_x
        self.text_y = text_y
        self.text_dragging = False
        
        self.diagonal_line_ids = []
        self.diagonal_fill_ids = []
        self.horizontal_fill_ids = []
        
        self.draw()
        self.enable_drag()

        for item_id in self.line_ids:
            self.canvas.tag_bind(item_id, "<Button-1>", self.on_click_with_animation_check)
            self.canvas.tag_bind(item_id, "<Double-Button-1>", self.on_double_click)

    def on_click_with_animation_check(self, event):
        if self.section:
            self.section.on_section_click(event)
            return
        
        # Только выделение — цвет НЕ меняется!
        DraggableMixin.selected_element = self

    def on_click(self, event):
        self.on_click_with_animation_check(event)

    def on_double_click(self, event):
        if not DraggableMixin.engineer_mode:
            return
            
        new_name = simpledialog.askstring(
            "Название стрелки",
            f"Введите название стрелки:\n(оставьте пустым, чтобы скрыть название)\nТекущее название: {self.name if self.show_name else '(нет)'}",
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
            self._update_name_only()
            
            if self.section:
                self.section.draw_section_name()

    def _update_name_only(self):
        if self.text_id:
            try:
                self.canvas.delete(self.text_id)
                if self.text_id in self.line_ids:
                    self.line_ids.remove(self.text_id)
            except:
                pass
            self.text_id = None
        
        self.draw_name()
        
        if self.text_id:
            self.canvas.tag_bind(self.text_id, "<Button-1>", self.on_click_with_animation_check)
            self.canvas.tag_bind(self.text_id, "<Double-Button-1>", self.on_double_click)
            self.canvas.tag_bind(self.text_id, "<ButtonPress-3>", self.on_text_drag_start)
            self.canvas.tag_bind(self.text_id, "<B3-Motion>", self.on_text_drag_motion)
            self.canvas.tag_bind(self.text_id, "<ButtonRelease-3>", self.on_text_drag_release)

    def start_blinking(self, interval_ms=2000):
        # УДАЛЕНО — мигание только от сервера
        pass

    def stop_blinking(self):
        # УДАЛЕНО
        pass

    def stop_all_animations(self):
        self.stop_blinking()
        self.stop_minus_animation()
        self.stop_plus_animation()

    def stop_minus_animation(self):
        if self.minus_animation_id:
            self.canvas.after_cancel(self.minus_animation_id)
            self.minus_animation_id = None
            self.minus_animation_active = False

    def stop_plus_animation(self):
        if self.plus_animation_id:
            self.canvas.after_cancel(self.plus_animation_id)
            self.plus_animation_id = None
            self.plus_animation_active = False

    def reset_state(self):
        self.stop_blinking()

    def redraw(self):
        old_hide_line = self.hide_line
        old_name = self.name
        old_show_name = self.show_name
        old_text_x = self.text_x
        old_text_y = self.text_y
        old_section = self.section
        
        self.delete()
        self.draw()
        self.hide_line = old_hide_line
        self.name = old_name
        self.show_name = old_show_name
        self.text_x = old_text_x
        self.text_y = old_text_y
        self.draw_name()
        self.enable_drag()
        
        if old_section:
            self.section = old_section
            for item_id in self.line_ids + ([self.text_id] if self.text_id else []):
                self.canvas.tag_unbind(item_id, "<ButtonPress-3>")
                self.canvas.tag_unbind(item_id, "<B3-Motion>")
                self.canvas.tag_unbind(item_id, "<ButtonRelease-3>")
                
                self.canvas.tag_bind(item_id, "<ButtonPress-3>", lambda e, sect=old_section: sect.on_section_drag_start(e))
                self.canvas.tag_bind(item_id, "<B3-Motion>", lambda e, sect=old_section: sect.on_section_drag_motion(e))
                self.canvas.tag_bind(item_id, "<ButtonRelease-3>", lambda e, sect=old_section: sect.on_section_drag_release(e))
        
        for item_id in self.line_ids:
            self.canvas.tag_bind(item_id, "<Button-1>", self.on_click_with_animation_check)
            self.canvas.tag_bind(item_id, "<Double-Button-1>", self.on_double_click)

    def draw_name(self):
        if self.show_name and self.name:
            if self.text_x is None or self.text_y is None:
                if hasattr(self, 'arrow_type') and self.arrow_type == "plus":
                    text_x = self.x
                    text_y = self.y + 35
                else:
                    text_x = self.x
                    text_y = self.y + 30
            else:
                text_x = self.text_x
                text_y = self.text_y
            
            self.text_id = self.canvas.create_text(
                text_x, text_y,
                text=self.name,
                fill="white",
                font=("Arial", 10, "bold"),
                anchor="center",
                tags=("arrow_text", str(id(self)))
            )
            
            self.canvas.tag_bind(self.text_id, "<ButtonPress-3>", self.on_text_drag_start)
            self.canvas.tag_bind(self.text_id, "<B3-Motion>", self.on_text_drag_motion)
            self.canvas.tag_bind(self.text_id, "<ButtonRelease-3>", self.on_text_drag_release)

    def on_text_drag_start(self, event):
        from draggable import DraggableMixin
        if not DraggableMixin.engineer_mode:
            return
        self.text_dragging = True
        self.text_drag_data = {"x": event.x, "y": event.y}
        self.canvas.config(cursor="fleur")
        return "break"
    
    def on_text_drag_motion(self, event):
        from draggable import DraggableMixin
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
        from draggable import DraggableMixin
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

    def delete(self):
        self.stop_all_animations()
        for item_id in self.line_ids:
            try:
                self.canvas.delete(item_id)
            except:
                pass
        self.line_ids.clear()
        self.tip_ids.clear()
        self.diagonal_line_ids.clear()
        self.diagonal_fill_ids.clear()
        self.horizontal_fill_ids.clear()
        self.text_id = None

    def draw(self):
        pass
    
    def to_dict(self):
        return {
            "class_name": self.__class__.__name__,
            "x": self.x,
            "y": self.y,
            "length": self.length,
            "width": self.width,
            "outline_color": self.outline_color,
            "fill_color": self.fill_color,
            "flip_horizontal": self.flip_horizontal,
            "flip_vertical": self.flip_vertical,
            "hide_line": self.hide_line,
            "name": self.name,
            "show_name": self.show_name,
            "text_x": self.text_x,
            "text_y": self.text_y
        }
    
    def set_hide_line(self, hide):
        if self.hide_line != hide:
            self.hide_line = hide
            self.redraw()
    
    def hide_horizontal_line(self):
        self.set_hide_line(True)
    
    def show_horizontal_line(self):
        self.set_hide_line(False)
    
    def toggle_horizontal_line(self):
        self.set_hide_line(not self.hide_line)


class BasePlusArrow(BaseArrow):
    def __init__(self, canvas, x, y, flip_horizontal=False, flip_vertical=False,
                 length=50, width=8, outline_color="white", fill_color="black",
                 hide_line=False, name="", show_name=False, text_x=None, text_y=None):
        super().__init__(canvas, x, y, flip_horizontal, flip_vertical, 
                        length, width, outline_color, fill_color, hide_line,
                        name, show_name, text_x, text_y)
        self.arrow_type = "plus"


class BaseMinusArrow(BaseArrow):
    def __init__(self, canvas, x, y, flip_horizontal=False, flip_vertical=False,
                 length=50, width=8, outline_color="white", fill_color="black",
                 hide_line=False, name="", show_name=False, text_x=None, text_y=None):
        super().__init__(canvas, x, y, flip_horizontal, flip_vertical, 
                        length, width, outline_color, fill_color, hide_line,
                        name, show_name, text_x, text_y)
        self.arrow_type = "minus"


def draw_arrow_common(self, kx, ky):
    offset = 1.9

    def ext(x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        l = math.hypot(dx, dy)
        if l == 0:
            return x0, y0, x1, y1
        ux, uy = dx / l, dy / l
        return (x0 - ux * offset, y0 - uy * offset, x1 + ux * offset, y1 + uy * offset)

    scale = 1.55
    x_center, y_center = self.x, self.y
    x1, y1 = x_center, y_center

    x0 = x1 - kx * self.length * scale * math.cos(math.radians(45))
    y0 = y1 + ky * self.length * scale * math.sin(math.radians(45))
    x2 = x1 + kx * self.length
    y2 = y1

    ox0, oy0, ox1_mid, oy1_mid = ext(x0, y0, x1, y1)
    ox1_mid2, oy1_mid2, ox2, oy2 = ext(x1, y1, x2, y2)

    outline_id = self.canvas.create_line(
        ox0, oy0, x1, y1, ox2, y2,
        width=self.width + 2, fill="white", capstyle=tk.BUTT
    )
    fill_id = self.canvas.create_line(
        x0, y0, x1, y1, x2, y2,
        width=self.width, fill=self.fill_color, capstyle=tk.BUTT
    )

    self.line_ids.extend([outline_id, fill_id])
    self.diagonal_line_ids.extend([outline_id, fill_id])
    self.diagonal_fill_ids.append(fill_id)
    self.tip_ids.extend([outline_id, fill_id])

    if not self.hide_line:
        x_left = x_center - kx * 80
        y_left = y_center
        oxl0, oyl0, oxl1, oyl1 = ext(x_left, y_left, x_left + kx * self.length, y_left)
        
        outline_h_id = self.canvas.create_line(oxl0, oyl0, oxl1, oyl1,
                                width=self.width + 2, fill="white", capstyle=tk.BUTT)
        fill_h_id = self.canvas.create_line(x_left, y_left, x_left + kx * self.length, y_left,
                                width=self.width, fill="black", capstyle=tk.BUTT)
        
        self.line_ids.extend([outline_h_id, fill_h_id])


def draw_up_arrow_common(self, kx, ky):
    offset = 1.2
    
    def ext(x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        l = math.hypot(dx, dy)
        if l == 0: 
            return x0, y0, x1, y1
        ux, uy = dx / l, dy / l
        return (x0 - ux * offset, y0 - uy * offset, x1 + ux * offset, y1 + uy * offset)

    extended_length = self.length * 1.3
    x_center, y_center = self.x, self.y
    
    if not self.hide_line:
        x_start = x_center - kx * extended_length
        x_end = x_center + kx * extended_length
        y_line = y_center
        ox0, oy0, ox1, oy1 = ext(x_start, y_line, x_end, y_line)
        
        outline_id = self.canvas.create_line(ox0, oy0, ox1, oy1,
                                             width=self.width + 2, fill="white")
        fill_id = self.canvas.create_line(x_start, y_line, x_end, y_line,
                                          width=self.width, fill=self.fill_color)
        
        self.line_ids.extend([outline_id, fill_id])
        self.horizontal_fill_ids.append(fill_id)

    horizontal_offset = 5
    x_diag_start = x_center + kx * horizontal_offset
    y_diag_start = y_center - ky * 20
    x_diag_end = x_diag_start + kx * self.length * math.cos(math.radians(45))
    y_diag_end = y_diag_start - ky * self.length * math.sin(math.radians(45))
    oxd0, oyd0, oxd1, oyd1 = ext(x_diag_start, y_diag_start, x_diag_end, y_diag_end)
    
    diag_outline_id = self.canvas.create_line(oxd0, oyd0, oxd1, oyd1,
                                              width=self.width + 2, fill="white")
    diag_fill_id = self.canvas.create_line(x_diag_start, y_diag_start, x_diag_end, y_diag_end,
                                           width=self.width, fill=self.fill_color)
    
    self.line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_fill_ids.append(diag_fill_id)
    self.tip_ids.extend([diag_outline_id, diag_fill_id])


def draw_up_arrow_short_left_common(self, kx, ky):
    offset = 1.2
    
    def ext(x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        l = math.hypot(dx, dy)
        if l == 0: 
            return x0, y0, x1, y1
        ux, uy = dx / l, dy / l
        return (x0 - ux * offset, y0 - uy * offset, x1 + ux * offset, y1 + uy * offset)

    extended_length = self.length * 1.3
    center_x, center_y = self.x, self.y
    
    if not self.hide_line:
        x_left_start = center_x - kx * extended_length
        x_left_end = center_x - kx * 20
        y_line = center_y
        
        ox_left0, oy_left0, ox_left1, oy_left1 = ext(x_left_start, y_line, x_left_end, y_line)
        left_outline = self.canvas.create_line(ox_left0, oy_left0, ox_left1, oy_left1,
                                               width=self.width + 2, fill="white")
        left_fill = self.canvas.create_line(x_left_start, y_line, x_left_end, y_line,
                                            width=self.width, fill=self.fill_color)
        
        self.line_ids.extend([left_outline, left_fill])
        self.horizontal_fill_ids.append(left_fill)
        
        x_right_start = center_x + kx * 5
        x_right_end = center_x + kx * extended_length
        y_line = center_y
        
        ox_right0, oy_right0, ox_right1, oy_right1 = ext(x_right_start, y_line, x_right_end, y_line)
        right_outline = self.canvas.create_line(ox_right0, oy_right0, ox_right1, oy_right1,
                                                width=self.width + 2, fill="white")
        right_fill = self.canvas.create_line(x_right_start, y_line, x_right_end, y_line,
                                             width=self.width, fill=self.fill_color)
        
        self.line_ids.extend([right_outline, right_fill])
        self.horizontal_fill_ids.append(right_fill)

    horizontal_offset = 5
    x_diag_start = center_x + kx * horizontal_offset
    y_diag_start = center_y - ky * 20
    x_diag_end = x_diag_start + kx * self.length * math.cos(math.radians(45))
    y_diag_end = y_diag_start - ky * self.length * math.sin(math.radians(45))
    oxd0, oyd0, oxd1, oyd1 = ext(x_diag_start, y_diag_start, x_diag_end, y_diag_end)
    
    diag_outline_id = self.canvas.create_line(oxd0, oyd0, oxd1, oyd1,
                                              width=self.width + 2, fill="white")
    diag_fill_id = self.canvas.create_line(x_diag_start, y_diag_start, x_diag_end, y_diag_end,
                                           width=self.width, fill=self.fill_color)
    
    self.line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_fill_ids.append(diag_fill_id)
    self.tip_ids.extend([diag_outline_id, diag_fill_id])


def draw_up_arrow_short_left_only_common(self, kx, ky):
    offset = 1.2
    
    def ext(x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        l = math.hypot(dx, dy)
        if l == 0: 
            return x0, y0, x1, y1
        ux, uy = dx / l, dy / l
        return (x0 - ux * offset, y0 - uy * offset, x1 + ux * offset, y1 + uy * offset)

    extended_length = self.length * 1.3
    center_x, center_y = self.x, self.y
    
    if not self.hide_line:
        x_left_start = center_x - kx * extended_length
        x_left_end = center_x - kx * 20
        y_line = center_y
        
        ox_left0, oy_left0, ox_left1, oy_left1 = ext(x_left_start, y_line, x_left_end, y_line)
        left_outline = self.canvas.create_line(ox_left0, oy_left0, ox_left1, oy_left1,
                                               width=self.width + 2, fill="white")
        left_fill = self.canvas.create_line(x_left_start, y_line, x_left_end, y_line,
                                            width=self.width, fill=self.fill_color)
        
        self.line_ids.extend([left_outline, left_fill])
        self.horizontal_fill_ids.append(left_fill)
    
    horizontal_offset = 5
    x_diag_start = center_x + kx * horizontal_offset
    y_diag_start = center_y - ky * 20
    x_diag_end = x_diag_start + kx * self.length * math.cos(math.radians(45))
    y_diag_end = y_diag_start - ky * self.length * math.sin(math.radians(45))
    oxd0, oyd0, oxd1, oyd1 = ext(x_diag_start, y_diag_start, x_diag_end, y_diag_end)
    
    diag_outline_id = self.canvas.create_line(oxd0, oyd0, oxd1, oyd1,
                                              width=self.width + 2, fill="white")
    diag_fill_id = self.canvas.create_line(x_diag_start, y_diag_start, x_diag_end, y_diag_end,
                                           width=self.width, fill=self.fill_color)
    
    self.line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_fill_ids.append(diag_fill_id)
    self.tip_ids.extend([diag_outline_id, diag_fill_id])


def draw_up_arrow_short_right_only_common(self, kx, ky):
    offset = 1.2
    
    def ext(x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        l = math.hypot(dx, dy)
        if l == 0: 
            return x0, y0, x1, y1
        ux, uy = dx / l, dy / l
        return (x0 - ux * offset, y0 - uy * offset, x1 + ux * offset, y1 + uy * offset)

    extended_length = self.length * 1.3
    center_x, center_y = self.x, self.y
    
    if not self.hide_line:
        x_right_start = center_x + kx * 20
        x_right_end = center_x + kx * extended_length
        y_line = center_y
        
        ox_right0, oy_right0, ox_right1, oy_right1 = ext(x_right_start, y_line, x_right_end, y_line)
        right_outline = self.canvas.create_line(ox_right0, oy_right0, ox_right1, oy_right1,
                                                width=self.width + 2, fill="white")
        right_fill = self.canvas.create_line(x_right_start, y_line, x_right_end, y_line,
                                             width=self.width, fill=self.fill_color)
        
        self.line_ids.extend([right_outline, right_fill])
        self.horizontal_fill_ids.append(right_fill)
    
    horizontal_offset = 5
    x_diag_start = center_x - kx * horizontal_offset
    y_diag_start = center_y - ky * 20
    x_diag_end = x_diag_start - kx * self.length * math.cos(math.radians(45))
    y_diag_end = y_diag_start - ky * self.length * math.sin(math.radians(45))
    oxd0, oyd0, oxd1, oyd1 = ext(x_diag_start, y_diag_start, x_diag_end, y_diag_end)
    
    diag_outline_id = self.canvas.create_line(oxd0, oyd0, oxd1, oyd1,
                                              width=self.width + 2, fill="white")
    diag_fill_id = self.canvas.create_line(x_diag_start, y_diag_start, x_diag_end, y_diag_end,
                                           width=self.width, fill=self.fill_color)
    
    self.line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_fill_ids.append(diag_fill_id)
    self.tip_ids.extend([diag_outline_id, diag_fill_id])


def draw_down_arrow_common(self, kx, ky):
    offset = 1.2
    
    def ext(x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        l = math.hypot(dx, dy)
        if l == 0: 
            return x0, y0, x1, y1
        ux, uy = dx / l, dy / l
        return (x0 - ux * offset, y0 - uy * offset, x1 + ux * offset, y1 + uy * offset)

    extended_length = self.length * 1.3
    x_center, y_center = self.x, self.y
    
    if not self.hide_line:
        x_start = x_center - kx * extended_length
        x_end = x_center + kx * extended_length
        y_line = y_center
        ox0, oy0, ox1, oy1 = ext(x_start, y_line, x_end, y_line)
        
        outline_id = self.canvas.create_line(ox0, oy0, ox1, oy1,
                                             width=self.width + 2, fill="white")
        fill_id = self.canvas.create_line(x_start, y_line, x_end, y_line,
                                          width=self.width, fill=self.fill_color)
        
        self.line_ids.extend([outline_id, fill_id])
        self.horizontal_fill_ids.append(fill_id)

    horizontal_offset = 5
    x_diag_start = x_center + kx * horizontal_offset
    y_diag_start = y_center + ky * 20
    x_diag_end = x_diag_start + kx * self.length * math.cos(math.radians(45))
    y_diag_end = y_diag_start + ky * self.length * math.sin(math.radians(45))
    oxd0, oyd0, oxd1, oyd1 = ext(x_diag_start, y_diag_start, x_diag_end, y_diag_end)
    
    diag_outline_id = self.canvas.create_line(oxd0, oyd0, oxd1, oyd1,
                                              width=self.width + 2, fill="white")
    diag_fill_id = self.canvas.create_line(x_diag_start, y_diag_start, x_diag_end, y_diag_end,
                                           width=self.width, fill=self.fill_color)
    
    self.line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_fill_ids.append(diag_fill_id)
    self.tip_ids.extend([diag_outline_id, diag_fill_id])


def draw_down_arrow_short_left_common(self, kx, ky):
    offset = 1.2
    
    def ext(x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        l = math.hypot(dx, dy)
        if l == 0: 
            return x0, y0, x1, y1
        ux, uy = dx / l, dy / l
        return (x0 - ux * offset, y0 - uy * offset, x1 + ux * offset, y1 + uy * offset)

    extended_length = self.length * 1.3
    center_x, center_y = self.x, self.y
    
    if not self.hide_line:
        x_left_start = center_x - kx * extended_length
        x_left_end = center_x - kx * 20
        y_line = center_y
        
        ox_left0, oy_left0, ox_left1, oy_left1 = ext(x_left_start, y_line, x_left_end, y_line)
        left_outline = self.canvas.create_line(ox_left0, oy_left0, ox_left1, oy_left1,
                                               width=self.width + 2, fill="white")
        left_fill = self.canvas.create_line(x_left_start, y_line, x_left_end, y_line,
                                            width=self.width, fill=self.fill_color)
        
        self.line_ids.extend([left_outline, left_fill])
        self.horizontal_fill_ids.append(left_fill)
        
        x_right_start = center_x + kx * 5
        x_right_end = center_x + kx * extended_length
        y_line = center_y
        
        ox_right0, oy_right0, ox_right1, oy_right1 = ext(x_right_start, y_line, x_right_end, y_line)
        right_outline = self.canvas.create_line(ox_right0, oy_right0, ox_right1, oy_right1,
                                                width=self.width + 2, fill="white")
        right_fill = self.canvas.create_line(x_right_start, y_line, x_right_end, y_line,
                                             width=self.width, fill=self.fill_color)
        
        self.line_ids.extend([right_outline, right_fill])
        self.horizontal_fill_ids.append(right_fill)
    
    horizontal_offset = 5
    x_diag_start = center_x + kx * horizontal_offset
    y_diag_start = center_y + ky * 20
    x_diag_end = x_diag_start + kx * self.length * math.cos(math.radians(45))
    y_diag_end = y_diag_start + ky * self.length * math.sin(math.radians(45))
    oxd0, oyd0, oxd1, oyd1 = ext(x_diag_start, y_diag_start, x_diag_end, y_diag_end)
    
    diag_outline_id = self.canvas.create_line(oxd0, oyd0, oxd1, oyd1,
                                              width=self.width + 2, fill="white")
    diag_fill_id = self.canvas.create_line(x_diag_start, y_diag_start, x_diag_end, y_diag_end,
                                           width=self.width, fill=self.fill_color)
    
    self.line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_fill_ids.append(diag_fill_id)
    self.tip_ids.extend([diag_outline_id, diag_fill_id])


def draw_down_arrow_short_left_only_common(self, kx, ky):
    offset = 1.2
    
    def ext(x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        l = math.hypot(dx, dy)
        if l == 0: 
            return x0, y0, x1, y1
        ux, uy = dx / l, dy / l
        return (x0 - ux * offset, y0 - uy * offset, x1 + ux * offset, y1 + uy * offset)

    extended_length = self.length * 1.3
    center_x, center_y = self.x, self.y
    
    if not self.hide_line:
        x_left_start = center_x - kx * extended_length
        x_left_end = center_x - kx * 20
        y_line = center_y
        
        ox_left0, oy_left0, ox_left1, oy_left1 = ext(x_left_start, y_line, x_left_end, y_line)
        left_outline = self.canvas.create_line(ox_left0, oy_left0, ox_left1, oy_left1,
                                               width=self.width + 2, fill="white")
        left_fill = self.canvas.create_line(x_left_start, y_line, x_left_end, y_line,
                                            width=self.width, fill=self.fill_color)
        
        self.line_ids.extend([left_outline, left_fill])
        self.horizontal_fill_ids.append(left_fill)
    
    horizontal_offset = 5
    x_diag_start = center_x + kx * horizontal_offset
    y_diag_start = center_y + ky * 20
    x_diag_end = x_diag_start + kx * self.length * math.cos(math.radians(45))
    y_diag_end = y_diag_start + ky * self.length * math.sin(math.radians(45))
    oxd0, oyd0, oxd1, oyd1 = ext(x_diag_start, y_diag_start, x_diag_end, y_diag_end)
    
    diag_outline_id = self.canvas.create_line(oxd0, oyd0, oxd1, oyd1,
                                              width=self.width + 2, fill="white")
    diag_fill_id = self.canvas.create_line(x_diag_start, y_diag_start, x_diag_end, y_diag_end,
                                           width=self.width, fill=self.fill_color)
    
    self.line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_fill_ids.append(diag_fill_id)
    self.tip_ids.extend([diag_outline_id, diag_fill_id])


def draw_down_arrow_short_right_only_common(self, kx, ky):
    offset = 1.2
    
    def ext(x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        l = math.hypot(dx, dy)
        if l == 0: 
            return x0, y0, x1, y1
        ux, uy = dx / l, dy / l
        return (x0 - ux * offset, y0 - uy * offset, x1 + ux * offset, y1 + uy * offset)

    extended_length = self.length * 1.3
    center_x, center_y = self.x, self.y
    
    if not self.hide_line:
        x_right_start = center_x + kx * 20
        x_right_end = center_x + kx * extended_length
        y_line = center_y
        
        ox_right0, oy_right0, ox_right1, oy_right1 = ext(x_right_start, y_line, x_right_end, y_line)
        right_outline = self.canvas.create_line(ox_right0, oy_right0, ox_right1, oy_right1,
                                                width=self.width + 2, fill="white")
        right_fill = self.canvas.create_line(x_right_start, y_line, x_right_end, y_line,
                                             width=self.width, fill=self.fill_color)
        
        self.line_ids.extend([right_outline, right_fill])
        self.horizontal_fill_ids.append(right_fill)
    
    horizontal_offset = 5
    x_diag_start = center_x - kx * horizontal_offset
    y_diag_start = center_y + ky * 20
    x_diag_end = x_diag_start - kx * self.length * math.cos(math.radians(45))
    y_diag_end = y_diag_start + ky * self.length * math.sin(math.radians(45))
    oxd0, oyd0, oxd1, oyd1 = ext(x_diag_start, y_diag_start, x_diag_end, y_diag_end)
    
    diag_outline_id = self.canvas.create_line(oxd0, oyd0, oxd1, oyd1,
                                              width=self.width + 2, fill="white")
    diag_fill_id = self.canvas.create_line(x_diag_start, y_diag_start, x_diag_end, y_diag_end,
                                           width=self.width, fill=self.fill_color)
    
    self.line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_line_ids.extend([diag_outline_id, diag_fill_id])
    self.diagonal_fill_ids.append(diag_fill_id)
    self.tip_ids.extend([diag_outline_id, diag_fill_id])


def draw_arrow_no_line_common(self, kx, ky):
    offset = 1.9

    def ext(x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        l = math.hypot(dx, dy)
        if l == 0:
            return x0, y0, x1, y1
        ux, uy = dx / l, dy / l
        return (x0 - ux * offset, y0 - uy * offset, x1 + ux * offset, y1 + uy * offset)

    scale = 1.55
    x_center, y_center = self.x, self.y
    x1, y1 = x_center, y_center

    x0 = x1 - kx * self.length * scale * math.cos(math.radians(45))
    y0 = y1 + ky * self.length * scale * math.sin(math.radians(45))
    x2 = x1 + kx * self.length
    y2 = y1

    ox0, oy0, ox1_mid, oy1_mid = ext(x0, y0, x1, y1)
    ox1_mid2, oy1_mid2, ox2, oy2 = ext(x1, y1, x2, y2)

    outline_id = self.canvas.create_line(
        ox0, oy0, x1, y1, ox2, y2,
        width=self.width + 2, fill="white", capstyle=tk.BUTT
    )
    fill_id = self.canvas.create_line(
        x0, y0, x1, y1, x2, y2,
        width=self.width, fill=self.fill_color, capstyle=tk.BUTT
    )

    self.line_ids.extend([outline_id, fill_id])
    self.diagonal_line_ids.extend([outline_id, fill_id])
    self.diagonal_fill_ids.append(fill_id)
    self.tip_ids.extend([outline_id, fill_id])


# Методы для рисования
BaseArrow._draw_arrow = draw_arrow_common
BaseMinusArrow._draw_arrow = draw_arrow_common
BaseArrow._draw_arrow_no_line = draw_arrow_no_line_common
BaseArrow._draw_up_arrow = draw_up_arrow_common
BaseArrow._draw_up_arrow_short_left = draw_up_arrow_short_left_common
BaseArrow._draw_up_arrow_short_left_only = draw_up_arrow_short_left_only_common
BaseArrow._draw_up_arrow_short_right_only = draw_up_arrow_short_right_only_common
BaseArrow._draw_down_arrow = draw_down_arrow_common
BaseArrow._draw_down_arrow_short_left = draw_down_arrow_short_left_common
BaseArrow._draw_down_arrow_short_left_only = draw_down_arrow_short_left_only_common
BaseArrow._draw_down_arrow_short_right_only = draw_down_arrow_short_right_only_common