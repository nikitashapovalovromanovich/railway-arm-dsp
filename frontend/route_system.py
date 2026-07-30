import tkinter as tk
from enum import Enum
from typing import Dict, List, Any, Optional
from tkinter import simpledialog, messagebox


class RouteStatus(Enum):
    POSSIBLE = "possible"
    ACTIVE = "active"
    IMPOSSIBLE = "impossible"
    BLOCKED = "blocked"


class RouteRule:
    def __init__(self, name: str, route_id: str, arrow_number: str, arrow_position: str,
                 paths: List = None, section: object = None, end_button: str = None, priority: int = 0):
        self.name = name
        self.route_id = route_id
        self.arrow_number = arrow_number
        self.arrow_position = arrow_position
        self.paths = paths or []
        self.section = section
        self.end_button = end_button
        self.priority = priority
        self.status = RouteStatus.IMPOSSIBLE
        self._current_highlight_color = None  # цвет только от сервера
    
    def check_condition(self, arrow_state: str) -> bool:
        return arrow_state == self.arrow_position
    
    def get_highlight_color(self) -> str:
        # Цвет приходит с сервера, не задаём локально
        return self._current_highlight_color or ""
    
    def set_highlight_color(self, color: str):
        self._current_highlight_color = color
    
    def highlight_paths(self, color: str, canvas=None):
        if not color:
            return
        self._current_highlight_color = color
        for path in self.paths:
            self._highlight_path(path, color, canvas)
    
    def _highlight_path(self, path, color: str, canvas=None):
        try:
            if hasattr(path, 'line_ids') and len(path.line_ids) >= 2:
                canvas = canvas or path.canvas
                if not hasattr(path, '_saved_color'):
                    path._saved_color = path.fill_color
                canvas.itemconfig(path.line_ids[1], fill=color)
        except:
            pass
    
    def reset_paths_highlight(self, canvas=None):
        for path in self.paths:
            self._reset_path_highlight(path, canvas)
        self._current_highlight_color = None
    
    def _reset_path_highlight(self, path, canvas=None):
        try:
            if hasattr(path, 'line_ids') and len(path.line_ids) >= 2:
                canvas = canvas or path.canvas
                original_color = getattr(path, '_saved_color', path.fill_color)
                canvas.itemconfig(path.line_ids[1], fill=original_color)
        except:
            pass
    
    def highlight_section(self, color: str, canvas=None):
        if not self.section or not color:
            return
        for element in self.section.elements:
            if not hasattr(element, '_saved_section_color'):
                element._saved_section_color = element.fill_color
            if hasattr(element, 'arrow_type'):
                if element.arrow_type == "plus" and hasattr(element, 'horizontal_fill_ids'):
                    for fill_id in element.horizontal_fill_ids:
                        try:
                            element.canvas.itemconfig(fill_id, fill=color)
                        except:
                            pass
                elif element.arrow_type == "minus" and hasattr(element, 'diagonal_fill_ids'):
                    for fill_id in element.diagonal_fill_ids:
                        try:
                            element.canvas.itemconfig(fill_id, fill=color)
                        except:
                            pass
            else:
                if hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                    try:
                        element.canvas.itemconfig(element.line_ids[1], fill=color)
                    except:
                        pass

    def reset_section_highlight(self, canvas=None):
        if not self.section:
            return
        for element in self.section.elements:
            original_color = getattr(element, '_saved_section_color', element.fill_color)
            if hasattr(element, 'arrow_type'):
                if element.arrow_type == "plus" and hasattr(element, 'horizontal_fill_ids'):
                    for fill_id in element.horizontal_fill_ids:
                        try:
                            element.canvas.itemconfig(fill_id, fill=original_color)
                        except:
                            pass
                elif element.arrow_type == "minus" and hasattr(element, 'diagonal_fill_ids'):
                    for fill_id in element.diagonal_fill_ids:
                        try:
                            element.canvas.itemconfig(fill_id, fill=original_color)
                        except:
                            pass
            else:
                if hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                    try:
                        element.canvas.itemconfig(element.line_ids[1], fill=original_color)
                    except:
                        pass

    def highlight_single_arrow(self, color: str, canvas=None):
        if not color:
            return
        element = self._find_arrow_element()
        if element is None:
            return
        if hasattr(element, 'horizontal_fill_ids') and element.horizontal_fill_ids:
            if not getattr(element, '_saved_horizontal_color', None):
                element._saved_horizontal_color = []
                for fill_id in element.horizontal_fill_ids:
                    try:
                        element._saved_horizontal_color.append(
                            element.canvas.itemcget(fill_id, "fill"))
                    except:
                        element._saved_horizontal_color.append(element.fill_color)
            for fill_id in element.horizontal_fill_ids:
                try:
                    element.canvas.itemconfig(fill_id, fill=color)
                except:
                    pass

    def reset_single_arrow_highlight(self, canvas=None):
        element = self._find_arrow_element()
        if element is None:
            return
        if hasattr(element, 'horizontal_fill_ids') and element.horizontal_fill_ids:
            saved_colors = getattr(element, '_saved_horizontal_color', None)
            for i, fill_id in enumerate(element.horizontal_fill_ids):
                try:
                    original = (saved_colors[i]
                                if saved_colors and i < len(saved_colors)
                                else element.fill_color)
                    element.canvas.itemconfig(fill_id, fill=original)
                except:
                    pass
            element._saved_horizontal_color = None

    def _find_arrow_element(self):
        try:
            import config as _cfg
            ui = getattr(_cfg, '_ui_manager_ref', None)
            if ui:
                bound = ui.arrow_bindings.get(self.arrow_number)
                if bound is not None:
                    return bound
        except Exception:
            pass

        if self.section:
            for element in self.section.elements:
                if (hasattr(element, 'name') and element.name == self.arrow_number):
                    return element

        try:
            from config import sections as all_sections
            for sec in all_sections:
                for element in sec.elements:
                    if (hasattr(element, 'name') and element.name == self.arrow_number):
                        return element
        except Exception:
            pass

        return None


class RouteSystem:
    def __init__(self, ui_manager):
        self.ui_manager = ui_manager
        self.rules: List[RouteRule] = []
        self.active_route: Optional[RouteRule] = None
        self._current_active_routes: Dict[str, RouteRule] = {}
    
    def add_route(self, route: RouteRule):
        self.rules.append(route)
        print(f"[RouteSystem] Добавлен маршрут: {route.name}")
    
    def get_route_for_button_and_position(self, button_name: str, arrow_number: str, arrow_position: str) -> Optional[RouteRule]:
        for route in self.rules:
            if (route.end_button == button_name and 
                route.arrow_number == arrow_number and 
                route.arrow_position == arrow_position):
                return route
        return None
    
    def on_arrow_animation_start(self, arrow_number: str):
        for button_name in ["1", "2", "4", "6", "НАП", "2-4"]:
            if button_name in self._current_active_routes:
                route = self._current_active_routes[button_name]
                if route.arrow_number == arrow_number:
                    route.reset_paths_highlight(self.ui_manager.canvas)
                    if route.arrow_position == "minus":
                        route.reset_section_highlight(self.ui_manager.canvas)
                    else:
                        route.reset_single_arrow_highlight(self.ui_manager.canvas)
                    self.ui_manager.set_route_button_state(button_name, False, None)
    
    def on_arrow_changed(self, arrow_number: str, new_state: str):
        if new_state == "no_control":
            return
        
        print(f"[RouteSystem] on_arrow_changed: стрелка {arrow_number} -> {new_state}")
        
        buttons_to_remove = []
        for button_name in list(self._current_active_routes.keys()):
            route = self._current_active_routes[button_name]
            if route.arrow_number == arrow_number:
                route.reset_paths_highlight(self.ui_manager.canvas)
                if route.arrow_position == "minus":
                    route.reset_section_highlight(self.ui_manager.canvas)
                else:
                    route.reset_single_arrow_highlight(self.ui_manager.canvas)
                self.ui_manager.set_route_button_state(button_name, False, None)
                buttons_to_remove.append(button_name)
        
        for button_name in buttons_to_remove:
            del self._current_active_routes[button_name]
        
        for button_name in ["1", "2", "4", "6", "НАП", "2-4"]:
            route = self.get_route_for_button_and_position(button_name, arrow_number, new_state)
            if route:
                print(f"[RouteSystem] Найден маршрут: {route.name}")
                self._current_active_routes[button_name] = route
                highlight_color = route.get_highlight_color()
                if highlight_color:
                    if route.paths:
                        route.highlight_paths(highlight_color, self.ui_manager.canvas)
                    if route.arrow_position == "minus":
                        if route.section:
                            route.highlight_section(highlight_color, self.ui_manager.canvas)
                    elif route.arrow_position == "plus":
                        route.highlight_single_arrow(highlight_color, self.ui_manager.canvas)
                    self.ui_manager.set_route_button_state(button_name, True, highlight_color)
                break
    
    def on_no_control_activated(self, arrow_number: str):
        for button_name, route in list(self._current_active_routes.items()):
            route.reset_paths_highlight(self.ui_manager.canvas)
            if route.arrow_position == "minus":
                route.reset_section_highlight(self.ui_manager.canvas)
            else:
                route.reset_single_arrow_highlight(self.ui_manager.canvas)
            self.ui_manager.set_route_button_state(button_name, False, None)
        self._current_active_routes.clear()
        print(f"[RouteSystem] Очищены все подсветки для стрелки {arrow_number}")
    
    def find_arrow_by_name(self, arrow_number: str):
        from config import elements, sections
        for section in sections:
            for element in section.elements:
                if hasattr(element, 'name') and element.name == arrow_number:
                    return element
        for element in elements:
            if hasattr(element, 'name') and element.name == arrow_number:
                return element
        return None
    
    def reset_arrow_highlight(self, arrow):
        if not arrow:
            return
        if hasattr(arrow, 'horizontal_fill_ids') and arrow.horizontal_fill_ids:
            original_color = getattr(arrow, '_saved_no_control_color', arrow.fill_color)
            for fill_id in arrow.horizontal_fill_ids:
                try:
                    arrow.canvas.itemconfig(fill_id, fill=original_color)
                except:
                    pass
        if hasattr(arrow, 'diagonal_fill_ids') and arrow.diagonal_fill_ids:
            for fill_id in arrow.diagonal_fill_ids:
                try:
                    arrow.canvas.itemconfig(fill_id, fill=arrow.fill_color)
                except:
                    pass
        arrow._saved_no_control_color = None
    
    def on_no_control_deactivated(self, arrow_number: str):
        arrow = self.find_arrow_by_name(arrow_number)
        if arrow:
            self.reset_arrow_highlight(arrow)
            if hasattr(arrow, 'arrow_type'):
                current_state = arrow.arrow_type
            else:
                class_name = arrow.__class__.__name__
                current_state = "plus" if "ARMUpLine" in class_name else "minus"
            self.on_arrow_changed(arrow_number, current_state)
    
    def get_current_active_route(self, button_name: str) -> Optional[RouteRule]:
        return self._current_active_routes.get(button_name)
    
    def activate_route(self, button_name: str, highlight_arrow: bool = True) -> bool:
        route = self.get_current_active_route(button_name)
        if not route:
            return False
        if self.active_route:
            self.deactivate_current_route()
        route.status = RouteStatus.ACTIVE
        self.active_route = route
        if highlight_arrow:
            color = route.get_highlight_color()
            if color:
                route.highlight_paths(color, self.ui_manager.canvas)
                if route.arrow_position == "minus":
                    route.highlight_section(color, self.ui_manager.canvas)
                else:
                    route.highlight_single_arrow(color, self.ui_manager.canvas)
            self.ui_manager.set_route_button_state(button_name, True, color)
        return True
    
    def deactivate_current_route(self):
        if self.active_route:
            highlight_color = self.active_route.get_highlight_color()
            self.active_route.status = RouteStatus.POSSIBLE
            if highlight_color:
                self.active_route.highlight_paths(highlight_color, self.ui_manager.canvas)
                if self.active_route.arrow_position == "minus":
                    self.active_route.highlight_section(highlight_color, self.ui_manager.canvas)
                else:
                    self.active_route.highlight_single_arrow(highlight_color, self.ui_manager.canvas)
            button_name = self.active_route.end_button
            self.ui_manager.set_route_button_state(button_name, True, highlight_color)
            self.active_route = None
    
    def create_route(self, end_button: str, arrow_number: str, arrow_position: str, paths: List, section: object):
        name = f"Стрелка {arrow_number} в {arrow_position} -> {end_button}"
        route_id = f"R_{end_button}_{arrow_number}_{arrow_position}_{len(self.rules)}_{id(end_button)}"
        existing = self.get_route_for_button_and_position(end_button, arrow_number, arrow_position)
        if existing:
            existing.paths = paths.copy()
            existing.section = section
            return existing
        route = RouteRule(
            name=name, route_id=route_id,
            arrow_number=arrow_number, arrow_position=arrow_position,
            paths=paths.copy(), section=section, end_button=end_button, priority=10
        )
        self.rules.append(route)
        print(f"[RouteSystem] Создан маршрут: {name}")
        return route
    
    def get_all_routes(self) -> List[RouteRule]:
        return self.rules
    
    def remove_all_routes(self):
        for route in self.rules:
            route.reset_paths_highlight(self.ui_manager.canvas)
            if route.arrow_position == "minus":
                route.reset_section_highlight(self.ui_manager.canvas)
            else:
                route.reset_single_arrow_highlight(self.ui_manager.canvas)
        self.rules.clear()
        self.active_route = None
        self._current_active_routes.clear()
        for button_name in ["1", "2", "4", "6", "НАП", "2-4"]:
            self.ui_manager.set_route_button_state(button_name, False, None)
        print("[RouteSystem] Все маршруты удалены")
    
    def reset_all_highlights(self):
        for route in self.rules:
            route.reset_paths_highlight(self.ui_manager.canvas)
            if route.arrow_position == "minus":
                route.reset_section_highlight(self.ui_manager.canvas)
            else:
                route.reset_single_arrow_highlight(self.ui_manager.canvas)
            route.status = RouteStatus.IMPOSSIBLE
        self._current_active_routes.clear()
        self.active_route = None
        for button_name in ["1", "2", "4", "6", "НАП", "2-4"]:
            self.ui_manager.set_route_button_state(button_name, False, None)
        print("[RouteSystem] Все маршруты деактивированы, подсветка сброшена")
    
    COLORS = {
        RouteStatus.POSSIBLE: "#8B0000",
        RouteStatus.ACTIVE: "#00FF00",
        RouteStatus.IMPOSSIBLE: "#555555",
        "NO_CONTROL": "#FF0000",
        "TEMP_CLEAR": None
    }
    
    def to_dict(self):
        from config import elements, sections
        routes_data = []
        for route in self.rules:
            path_indices = []
            for path in route.paths:
                if path in elements:
                    path_indices.append(elements.index(path))
            section_index = sections.index(route.section) if route.section in sections else None
            routes_data.append({
                "name": route.name,
                "route_id": route.route_id,
                "arrow_number": route.arrow_number,
                "arrow_position": route.arrow_position,
                "paths": path_indices,
                "section": section_index,
                "end_button": route.end_button,
                "priority": route.priority
            })
        return routes_data
    
    def from_dict(self, data, elements_list, sections_list):
        self.rules.clear()
        self._current_active_routes.clear()
        self.active_route = None
        for route_data in data:
            paths = []
            for path_idx in route_data.get("paths", []):
                if 0 <= path_idx < len(elements_list):
                    path = elements_list[path_idx]
                    if path.__class__.__name__ == 'PathElement':
                        paths.append(path)
            section = None
            section_idx = route_data.get("section")
            if section_idx is not None and 0 <= section_idx < len(sections_list):
                section = sections_list[section_idx]
            route = RouteRule(
                name=route_data["name"],
                route_id=route_data["route_id"],
                arrow_number=route_data["arrow_number"],
                arrow_position=route_data["arrow_position"],
                paths=paths,
                section=section,
                end_button=route_data["end_button"],
                priority=route_data.get("priority", 0)
            )
            route.status = RouteStatus.IMPOSSIBLE
            self.rules.append(route)
        print(f"[RouteSystem] Восстановлено {len(self.rules)} маршрутов")
    
    def update_arrow_element(self, arrow_number: str, new_element):

        for route in self.rules:
            if route.arrow_number == arrow_number:
                # Обновляем элемент в секции, если он там есть
                if route.section:
                    for i, elem in enumerate(route.section.elements):
                        if hasattr(elem, 'name') and elem.name == arrow_number:
                            route.section.elements[i] = new_element
                            break
                # Обновляем в текущих активных маршрутах
                if route.end_button in self._current_active_routes:
                    active_route = self._current_active_routes.get(route.end_button)
                    if active_route and active_route.arrow_number == arrow_number:
                        self._current_active_routes[route.end_button] = route
                print(f"[RouteSystem] Обновлена ссылка на стрелку {arrow_number} в маршруте {route.name}")