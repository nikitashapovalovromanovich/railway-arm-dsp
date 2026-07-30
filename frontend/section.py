import tkinter as tk
import threading
from config import elements as global_elements, root, active_animations
from animation import stop_animation_for_arrow


class Section:
    def __init__(self, canvas, name, elements):
        self.canvas = canvas
        self.name = name
        self.elements = elements
        self.color_state = 0
        self.fill_color = "black"
        self.section_text_id = None
        self.animation_active = False
        self.section_animations = {}
        self.animation_threads = []
        self.visible = True
        
        self.text_x = None
        self.text_y = None
        self.text_dragging = False

        for element in self.elements:
            self.bind_element_to_section(element)

        self.draw_section_name()

    def reset_color(self):
        self.color_state = 0
        self.fill_color = "black"
        
        for element in self.elements:
            element.fill_color = "black"
            element.color_state = 0
            
            if hasattr(element, 'arrow_type'):
                if element.arrow_type == "minus" and hasattr(element, 'diagonal_fill_ids'):
                    for fill_id in element.diagonal_fill_ids:
                        try:
                            element.canvas.itemconfig(fill_id, fill="black")
                        except:
                            pass
                elif element.arrow_type == "plus" and hasattr(element, 'horizontal_fill_ids'):
                    for fill_id in element.horizontal_fill_ids:
                        try:
                            element.canvas.itemconfig(fill_id, fill="black")
                        except:
                            pass
            elif hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                try:
                    element.canvas.itemconfig(element.line_ids[1], fill="black")
                except:
                    pass

    def set_visibility(self, visible):
        self.visible = visible
        if visible:
            self.draw_section_name()
        elif self.section_text_id:
            self.canvas.delete(self.section_text_id)
            self.section_text_id = None

    def bind_element_to_section(self, element):
        element.section = self
        element.disable_drag()
        
        for item_id in element.line_ids + ([element.text_id] if hasattr(element, 'text_id') and element.text_id else []):
            self.canvas.tag_unbind(item_id, "<ButtonPress-3>")
            self.canvas.tag_unbind(item_id, "<B3-Motion>")
            self.canvas.tag_unbind(item_id, "<ButtonRelease-3>")
            self.canvas.tag_bind(item_id, "<ButtonPress-3>", lambda e, sect=self: sect.on_section_drag_start(e))
            self.canvas.tag_bind(item_id, "<B3-Motion>", lambda e, sect=self: sect.on_section_drag_motion(e))
            self.canvas.tag_bind(item_id, "<ButtonRelease-3>", lambda e, sect=self: sect.on_section_drag_release(e))

    def unbind_elements_from_section(self):
        for element in self.elements:
            element.section = None
            for item_id in element.line_ids + ([element.text_id] if hasattr(element, 'text_id') and element.text_id else []):
                self.canvas.tag_unbind(item_id, "<ButtonPress-3>")
                self.canvas.tag_unbind(item_id, "<B3-Motion>")
                self.canvas.tag_unbind(item_id, "<ButtonRelease-3>")
            element.enable_drag()

    def draw_section_name(self):
        if not self.visible:
            if self.section_text_id:
                self.canvas.delete(self.section_text_id)
                self.section_text_id = None
            return

        if self.section_text_id:
            self.canvas.delete(self.section_text_id)

        if self.text_x is not None and self.text_y is not None:
            center_x = self.text_x
            text_y = self.text_y
        else:
            x_coords = [element.x for element in self.elements]
            y_coords = [element.y for element in self.elements]
            center_x = sum(x_coords) / len(x_coords)
            min_y = min(y_coords)
            text_y = min_y - 40

            for element in self.elements:
                element_top = element.y - 20
                if abs(text_y - element_top) < 10:
                    text_y = element_top - 20

        self.section_text_id = self.canvas.create_text(
            center_x, text_y,
            text=self.name,
            fill="white",
            font=("Arial", 10, "bold"),
            tags="section_text"
        )

        self.canvas.tag_bind(self.section_text_id, "<Button-1>", self.on_section_click)
        self.canvas.tag_bind(self.section_text_id, "<ButtonPress-3>", self.on_text_drag_start)
        self.canvas.tag_bind(self.section_text_id, "<B3-Motion>", self.on_text_drag_motion)
        self.canvas.tag_bind(self.section_text_id, "<ButtonRelease-3>", self.on_text_drag_release)
        self.canvas.tag_bind(self.section_text_id, "<Double-Button-1>", self.on_text_double_click)

    def on_text_drag_start(self, event):
        from draggable import DraggableMixin
        if not DraggableMixin.engineer_mode:
            return
        self.text_dragging = True
        self.text_drag_data = {"x": event.x, "y": event.y}
        self.canvas.config(cursor="fleur")
    
    def on_text_drag_motion(self, event):
        from draggable import DraggableMixin
        if not DraggableMixin.engineer_mode or not self.text_dragging:
            return
        
        dx = event.x - self.text_drag_data["x"]
        dy = event.y - self.text_drag_data["y"]
        
        if self.section_text_id:
            self.canvas.move(self.section_text_id, dx, dy)
            coords = self.canvas.coords(self.section_text_id)
            if coords:
                self.text_x = coords[0]
                self.text_y = coords[1]
        
        self.text_drag_data["x"] = event.x
        self.text_drag_data["y"] = event.y
    
    def on_text_drag_release(self, event):
        from draggable import DraggableMixin
        self.text_dragging = False
        self.canvas.config(cursor="")
        
        if self.section_text_id:
            coords = self.canvas.coords(self.section_text_id)
            if coords:
                self.text_x = coords[0]
                self.text_y = coords[1]
        
        DraggableMixin.selected_element = self

    def on_text_double_click(self, event):
        from draggable import DraggableMixin
        if not DraggableMixin.engineer_mode:
            return
        
        self.text_x = None
        self.text_y = None
        self.draw_section_name()

    def move_text_by(self, dx, dy):
        if self.section_text_id:
            self.canvas.move(self.section_text_id, dx, dy)
            coords = self.canvas.coords(self.section_text_id)
            if coords:
                self.text_x = coords[0]
                self.text_y = coords[1]

    def on_section_click(self, event):
        from draggable import DraggableMixin
        
        if event.widget == self.canvas:
            item_id = self.canvas.find_withtag("current")
            if item_id and item_id[0] == self.section_text_id:
                DraggableMixin.selected_element = self
                return
        
        # Только выделение — цвет НЕ меняется!
        DraggableMixin.selected_element = self

    def on_section_drag_start(self, event):
        from draggable import DraggableMixin
        if not DraggableMixin.engineer_mode:
            return
        self.drag_data = {"x": event.x, "y": event.y}
        DraggableMixin.selected_element = self

    def on_section_drag_motion(self, event):
        from draggable import DraggableMixin
        if not DraggableMixin.engineer_mode or not hasattr(self, 'drag_data'):
            return
        dx = event.x - self.drag_data["x"]
        dy = event.y - self.drag_data["y"]
        self.move_by(dx, dy)
        self.drag_data = {"x": event.x, "y": event.y}

    def on_section_drag_release(self, event):
        pass

    def move_by(self, dx, dy):
        for element in self.elements:
            element.x += dx
            element.y += dy
            for line_id in element.line_ids:
                self.canvas.move(line_id, dx, dy)
            if hasattr(element, "text_id") and element.text_id:
                self.canvas.move(element.text_id, dx, dy)

        if self.text_x is not None and self.text_y is not None:
            self.text_x += dx
            self.text_y += dy
        
        if self.section_text_id:
            self.canvas.move(self.section_text_id, dx, dy)

    def start_parallel_animation_for_section(self):
        if self.animation_active:
            self.stop_animation_for_section()
            return

        self.animation_active = True
        self.animation_threads = []

        for element in self.elements:
            if hasattr(element, 'arrow_type'):
                thread = threading.Thread(
                    target=self._animate_element_in_thread,
                    args=(element,),
                    daemon=True
                )
                self.animation_threads.append(thread)
                thread.start()

    def _animate_element_in_thread(self, element):
        try:
            if element.arrow_type == "plus":
                self._start_plus_animation_for_element(element, is_section_animation=True)
            elif element.arrow_type == "minus":
                self._start_minus_animation_for_element(element, is_section_animation=True)
        except Exception as e:
            print(f"Ошибка при анимации элемента: {e}")

    def start_mixed_animation_for_section(self):
        if self.animation_active:
            self.stop_animation_for_section()
            return

        self.animation_active = True
        self.animation_threads = []

        for element in self.elements:
            if hasattr(element, 'arrow_type'):
                if element.arrow_type == "plus":
                    thread = threading.Thread(
                        target=self._start_plus_animation_for_element,
                        args=(element, True),
                        daemon=True
                    )
                elif element.arrow_type == "minus":
                    thread = threading.Thread(
                        target=self._start_minus_animation_for_element,
                        args=(element, True),
                        daemon=True
                    )
                self.animation_threads.append(thread)
                thread.start()

    def _start_plus_animation_for_element(self, arrow, is_section_animation=False):
        from animation import start_plus_animation_for_arrow
        start_plus_animation_for_arrow(arrow)

    def _start_minus_animation_for_element(self, arrow, is_section_animation=False):
        from animation import start_minus_animation_for_arrow
        start_minus_animation_for_arrow(arrow)

    def stop_animation_for_section(self):
        if not self.animation_active:
            return

        self.animation_threads = []

        for element in self.elements:
            if hasattr(element, 'minus_animation_active'):
                element.minus_animation_active = False
            if hasattr(element, 'plus_animation_active'):
                element.plus_animation_active = False
            if hasattr(element, 'minus_animation_id'):
                element.minus_animation_id = None
            if hasattr(element, 'plus_animation_id'):
                element.plus_animation_id = None

        for element in list(active_animations.keys()):
            if element in self.elements:
                animation_id = active_animations.get(element)
                if root and animation_id:
                    root.after_cancel(animation_id)
                del active_animations[element]

        self.section_animations.clear()
        self.animation_active = False

    def delete(self):
        self.stop_animation_for_section()
        if self.section_text_id:
            self.canvas.delete(self.section_text_id)
            self.section_text_id = None

    def to_dict(self):
        element_indices = []
        for element in self.elements:
            try:
                idx = global_elements.index(element)
                element_indices.append(idx)
            except (ValueError, NameError):
                continue

        return {
            "class_name": "Section",
            "name": self.name,
            "elements": element_indices,
            "color_state": self.color_state,
            "fill_color": self.fill_color,
            "visible": self.visible,
            "text_x": self.text_x,
            "text_y": self.text_y
        }