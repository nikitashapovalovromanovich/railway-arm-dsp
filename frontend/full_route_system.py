import tkinter as tk
from typing import List, Dict, Optional
from tkinter import simpledialog, messagebox
from config import elements


class FullRoute:
    def __init__(self, name: str, route_id: str, arrows: List[Dict], paths: List, end_button: str):
        self.name = name
        self.route_id = route_id
        self.arrows = arrows
        self.paths = paths
        self.end_button = end_button
        self.is_active = False
        self._saved_colors = {}
        self._current_color = ""

    def get_highlight_color(self) -> str:
        return self._current_color
    
    def set_highlight_color(self, color: str):
        self._current_color = color

    def highlight(self, canvas=None):
        print(f"[FullRoute.highlight] route={self.name}")
        self.is_active = True
        color = self._current_color
        if not color:
            print(f"[FullRoute.highlight] Нет цвета от сервера для {self.name}, используем зелёный по умолчанию")
            color = "green"
        for path in self.paths:
            self._highlight_path(path, color, canvas)
        for arrow_info in self.arrows:
            self._highlight_arrow(arrow_info, color, canvas)

    def unhighlight(self, canvas=None):
        self.is_active = False
        for path in self.paths:
            self._unhighlight_path(path, canvas)
        for arrow_info in self.arrows:
            self._unhighlight_arrow(arrow_info, canvas)
        self._saved_colors.clear()
        print(f"[FullRoute.unhighlight] Снята подсветка с маршрута {self.name}")

    def _find_arrow_element(self, arrow_number: str, section=None):
        
        try:
            import config as _cfg
            ui = getattr(_cfg, '_ui_manager_ref', None)
            if ui:
                bound = ui.arrow_bindings.get(arrow_number)
                if bound is not None and bound in elements:
                    return bound
        except:
            pass
        
        # Сначала ищем в указанной секции
        if section:
            for elem in section.elements:
                if hasattr(elem, 'name') and elem.name == arrow_number and hasattr(elem, 'arrow_type'):
                    return elem
        
        # Затем ищем везде
        for elem in elements:
            if hasattr(elem, 'name') and elem.name == arrow_number and hasattr(elem, 'arrow_type'):
                return elem
        return None

    def _get_current_arrow_element(self, arrow_info: dict):
        arrow_number = arrow_info.get("arrow_number", "")
        section = arrow_info.get("section")
        element = arrow_info.get("element")
        
        if element is None:
            element = self._find_arrow_element(arrow_number, section)
        
        return element

    def _highlight_path(self, path, color, canvas=None):
        if not color:
            return
        canvas = canvas or getattr(path, 'canvas', None)
        if not canvas:
            return
        if hasattr(path, 'line_ids') and len(path.line_ids) >= 2:
            pid = id(path)
            if pid not in self._saved_colors:
                self._saved_colors[pid] = {}
            try:
                # СОХРАНЯЕМ ОРИГИНАЛЬНЫЙ ЦВЕТ 
                key = 'path_line'
                if key not in self._saved_colors[pid]:
                    self._saved_colors[pid][key] = canvas.itemcget(path.line_ids[1], "fill")
                canvas.itemconfig(path.line_ids[1], fill=color)
            except:
                pass

    def _unhighlight_path(self, path, canvas=None):
        canvas = canvas or getattr(path, 'canvas', None)
        if not canvas:
            return
        pid = id(path)
        saved = self._saved_colors.get(pid, {})
        if hasattr(path, 'line_ids') and len(path.line_ids) >= 2:
            try:
                # ВОССТАНАВЛИВАЕМ ИЗ СОХРАНЁННОГО 
                original = saved.get('path_line', 'black')
                canvas.itemconfig(path.line_ids[1], fill=original)
            except:
                pass
        if pid in self._saved_colors:
            del self._saved_colors[pid]

    def _highlight_arrow(self, arrow_info: dict, color, canvas=None):
        if not color:
            return
        element = self._get_current_arrow_element(arrow_info)
        if element is None:
            print(f"[_highlight_arrow] Элемент не найден: {arrow_info}")
            return
        
        position = arrow_info.get("arrow_position")
        element_type = arrow_info.get("element_type", "arrow")
        
        c = canvas or getattr(element, 'canvas', None)
        if not c:
            return
        
        elem_id = id(element)
        if elem_id not in self._saved_colors:
            self._saved_colors[elem_id] = {}
        
        if element_type != "arrow" or (not hasattr(element, 'arrow_type')):
            if hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                try:
                    key = 'line'
                    if key not in self._saved_colors[elem_id]:
                        self._saved_colors[elem_id][key] = c.itemcget(element.line_ids[1], "fill")
                    c.itemconfig(element.line_ids[1], fill=color)
                except:
                    pass
            return
        
        if position == "plus":
            if hasattr(element, 'horizontal_fill_ids') and element.horizontal_fill_ids:
                for i, fid in enumerate(element.horizontal_fill_ids):
                    try:
                        key = f'h{i}'
                        if key not in self._saved_colors[elem_id]:
                            self._saved_colors[elem_id][key] = c.itemcget(fid, "fill")
                        c.itemconfig(fid, fill=color)
                    except:
                        pass
            elif hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                try:
                    key = 'line'
                    if key not in self._saved_colors[elem_id]:
                        self._saved_colors[elem_id][key] = c.itemcget(element.line_ids[1], "fill")
                    c.itemconfig(element.line_ids[1], fill=color)
                except:
                    pass
        else:
            if hasattr(element, 'diagonal_fill_ids') and element.diagonal_fill_ids:
                for i, fid in enumerate(element.diagonal_fill_ids):
                    try:
                        key = f'd{i}'
                        if key not in self._saved_colors[elem_id]:
                            self._saved_colors[elem_id][key] = c.itemcget(fid, "fill")
                        c.itemconfig(fid, fill=color)
                    except:
                        pass
            elif hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                try:
                    key = 'line'
                    if key not in self._saved_colors[elem_id]:
                        self._saved_colors[elem_id][key] = c.itemcget(element.line_ids[1], "fill")
                    c.itemconfig(element.line_ids[1], fill=color)
                except:
                    pass

    def _unhighlight_arrow(self, arrow_info: dict, canvas=None):
        element = self._get_current_arrow_element(arrow_info)
        if element is None:
            return
        
        element_type = arrow_info.get("element_type", "arrow")
        
        c = canvas or getattr(element, 'canvas', None)
        if not c:
            return
        
        orig = getattr(element, 'fill_color', 'black')
        elem_id = id(element)
        saved = self._saved_colors.get(elem_id, {})
        
        if element_type != "arrow" or (not hasattr(element, 'arrow_type')):
            if hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                try:
                    c.itemconfig(element.line_ids[1], fill=saved.get('line', orig))
                except:
                    pass
            if elem_id in self._saved_colors:
                del self._saved_colors[elem_id]
            return
        
        if hasattr(element, 'horizontal_fill_ids') and element.horizontal_fill_ids:
            for i, fid in enumerate(element.horizontal_fill_ids):
                try:
                    c.itemconfig(fid, fill=saved.get(f'h{i}', orig))
                except:
                    pass
        
        if hasattr(element, 'diagonal_fill_ids') and element.diagonal_fill_ids:
            for i, fid in enumerate(element.diagonal_fill_ids):
                try:
                    c.itemconfig(fid, fill=saved.get(f'd{i}', orig))
                except:
                    pass
        
        if hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
            try:
                c.itemconfig(element.line_ids[1], fill=saved.get('line', orig))
            except:
                pass
        
        if elem_id in self._saved_colors:
            del self._saved_colors[elem_id]

    def to_dict(self):
        from config import elements, sections
        path_indices = []
        for p in self.paths:
            if p in elements:
                path_indices.append(elements.index(p))
        arrows_serialized = []
        for a in self.arrows:
            sec = a.get("section")
            sec_idx = sections.index(sec) if sec in sections else None
            elem = a.get("element")
            elem_idx = elements.index(elem) if elem in elements else None
            arrows_serialized.append({
                "arrow_number": a.get("arrow_number", ""),
                "arrow_position": a.get("arrow_position", ""),
                "element_name": a.get("element_name", ""),
                "element_type": a.get("element_type", "arrow"),
                "element_idx": elem_idx,
                "section": sec_idx,
            })
        
        end_button = self.end_button
        if end_button == "2 - 4":
            end_button = "2-4"
        
        return {
            "name": self.name,
            "route_id": self.route_id,
            "arrows": arrows_serialized,
            "paths": path_indices,
            "end_button": end_button,
        }

    @classmethod
    def from_dict(cls, data: dict, elements_list, sections_list):
        paths = []
        for idx in data.get("paths", []):
            if 0 <= idx < len(elements_list):
                p = elements_list[idx]
                if p.__class__.__name__ == "PathElement":
                    paths.append(p)
        
        arrows = []
        for a in data.get("arrows", []):
            sec = None
            sec_idx = a.get("section")
            if sec_idx is not None and 0 <= sec_idx < len(sections_list):
                sec = sections_list[sec_idx]
            
            elem = None
            elem_idx = a.get("element_idx")
            if elem_idx is not None and 0 <= elem_idx < len(elements_list):
                elem = elements_list[elem_idx]
            
            arrows.append({
                "arrow_number": a.get("arrow_number", ""),
                "arrow_position": a.get("arrow_position", ""),
                "element_name": a.get("element_name", ""),
                "element_type": a.get("element_type", "arrow"),
                "element": elem,
                "section": sec,
            })
        
        end_button = data["end_button"]
        
        if end_button == "2-4":
            end_button = "2 - 4"
        
        route = cls(
            name=data["name"],
            route_id=data["route_id"],
            arrows=arrows,
            paths=paths,
            end_button=end_button,
        )
        
        return route


class FullRouteSystem:
    def __init__(self, ui_manager):
        self.ui_manager = ui_manager
        self.routes: List[FullRoute] = []
        self.active_routes: Dict[str, List[FullRoute]] = {}
        self._pending_arrows = {}
        
        self.ROUTE_SIGNALS_CONFIG = {
            "FR_1_0": {
                "train": {"Н": "green", "Ч2": "black", "Ч1": "red"},
                "shunting": {"М1": "blue", "М4": "blue", "М6": "blue"}
            },
            "FR_1_1": {
                "train": {"Н": "green", "Ч1": "black", "Ч2": "red"},
                "shunting": {"М1": "black", "М4": "blue", "М6": "blue"}
            },
            "FR_2-4_2": {
                "train": {},
                "shunting": {"М2": "black", "М6": "white", "М4": "blue"}
            },
            "FR_2-4_3": {
                "train": {},
                "shunting": {"М2": "white", "М4": "white", "М6": "blue"}
            },
            "FR_6_5": {
                "train": {},
                "shunting": {"М2": "white", "М8": "white", "М6": "blue"}
            },
            "FR_6_6": {
                "train": {},
                "shunting": {"М2": "white", "М10": "white", "М8": "blue"}
            },
            "FR_M6_M2": {
                "train": {},
                "shunting": {"М6": "white", "М2": "white", "М4": "blue"}
            },
            # ===== НОВЫЕ МАРШРУТЫ =====
            "FR_M4_M2": {
                "train": {},
                "shunting": {"М4": "white", "М2": "white", "М6": "blue"}
            },
            "FR_M8_M2": {
                "train": {},
                "shunting": {"М8": "white", "М2": "white", "М6": "blue"}
            },
            "FR_M10_M2": {
                "train": {},
                "shunting": {"М10": "white", "М2": "white", "М8": "blue"}
            },
            "FR_M1_N": {
                "train": {"Н": "green", "Ч1": "red", "Ч2": "red"},
                "shunting": {"М1": "white", "М4": "blue", "М6": "blue"}
            },
        }
        
        self.create_m6_m2_route()
        self.create_all_reverse_routes()

    def create_all_reverse_routes(self):
        
        from config import elements
        
        # Поиск элементов
        arrow_1 = None
        arrow_2 = None
        arrow_4 = None
        arrow_6 = None
        path_nap = None
        path_sap = None
        path_ts1 = None
        path_ts2 = None
        path_ts3 = None
        
        for elem in elements:
            if hasattr(elem, 'name'):
                if elem.name == "1" and hasattr(elem, 'arrow_type'):
                    arrow_1 = elem
                elif elem.name == "2" and hasattr(elem, 'arrow_type'):
                    arrow_2 = elem
                elif elem.name == "4" and hasattr(elem, 'arrow_type'):
                    arrow_4 = elem
                elif elem.name == "6" and hasattr(elem, 'arrow_type'):
                    arrow_6 = elem
                elif elem.name == "NAP":
                    path_nap = elem
                elif elem.name == "SAP":
                    path_sap = elem
                elif elem.name == "TS1":
                    path_ts1 = elem
                elif elem.name == "TS2":
                    path_ts2 = elem
                elif elem.name == "TS3":
                    path_ts3 = elem
        
        # Создаём М4 → М2
        if arrow_2 and arrow_4 and path_ts1:
            # Проверяем, не существует ли уже такой маршрут
            exists = any(r.route_id == "FR_M4_M2" for r in self.routes)
            if not exists:
                route = FullRoute(
                    name="М4 → М2 (через 1Т)",
                    route_id="FR_M4_M2",
                    arrows=[
                        {"arrow_number": "2", "arrow_position": "plus", "element": arrow_2, "element_type": "arrow", "element_name": "2", "section": None},
                        {"arrow_number": "4", "arrow_position": "plus", "element": arrow_4, "element_type": "arrow", "element_name": "4", "section": None}
                    ],
                    paths=[path_ts1],
                    end_button="2-4"
                )
                self.routes.append(route)
                print(f"[FullRouteSystem] Создан маршрут М4→М2")
        
        # Создаём М8 → М2
        if arrow_2 and arrow_6 and path_ts2:
            exists = any(r.route_id == "FR_M8_M2" for r in self.routes)
            if not exists:
                route = FullRoute(
                    name="М8 → М2 (через 2Т)",
                    route_id="FR_M8_M2",
                    arrows=[
                        {"arrow_number": "2", "arrow_position": "minus", "element": arrow_2, "element_type": "arrow", "element_name": "2", "section": None},
                        {"arrow_number": "6", "arrow_position": "plus", "element": arrow_6, "element_type": "arrow", "element_name": "6", "section": None}
                    ],
                    paths=[path_ts2],
                    end_button="6"
                )
                self.routes.append(route)
                print(f"[FullRouteSystem] Создан маршрут М8→М2")
        
        # Создаём М10 → М2
        if arrow_2 and arrow_6 and path_ts2 and path_ts3:
            exists = any(r.route_id == "FR_M10_M2" for r in self.routes)
            if not exists:
                route = FullRoute(
                    name="М10 → М2 (через 3Т)",
                    route_id="FR_M10_M2",
                    arrows=[
                        {"arrow_number": "2", "arrow_position": "minus", "element": arrow_2, "element_type": "arrow", "element_name": "2", "section": None},
                        {"arrow_number": "6", "arrow_position": "minus", "element": arrow_6, "element_type": "arrow", "element_name": "6", "section": None}
                    ],
                    paths=[path_ts2, path_ts3],
                    end_button="6"
                )
                self.routes.append(route)
                print(f"[FullRouteSystem] Создан маршрут М10→М2")
        
        # Создаём М1 → Н
        if arrow_1 and path_nap:
            exists = any(r.route_id == "FR_M1_N" for r in self.routes)
            if not exists:
                route = FullRoute(
                    name="М1 → Н",
                    route_id="FR_M1_N",
                    arrows=[
                        {"arrow_number": "1", "arrow_position": "plus", "element": arrow_1, "element_type": "arrow", "element_name": "1", "section": None}
                    ],
                    paths=[path_nap],
                    end_button="1"
                )
                self.routes.append(route)
                print(f"[FullRouteSystem] Создан маршрут М1→Н")

    def create_m6_m2_route(self):
        from config import elements
        
        arrow_4 = None
        arrow_2 = None
        path_ts1 = None
        
        for elem in elements:
            if hasattr(elem, 'name'):
                if elem.name == "4" and hasattr(elem, 'arrow_type'):
                    arrow_4 = elem
                elif elem.name == "2" and hasattr(elem, 'arrow_type'):
                    arrow_2 = elem
                elif elem.name == "TS1":
                    path_ts1 = elem
        
        if not all([arrow_4, arrow_2, path_ts1]):
            print("[FullRouteSystem] Не все элементы найдены для маршрута М6→М2")
            return
        
        for route in self.routes:
            if route.route_id == "FR_M6_M2":
                print("[FullRouteSystem] Маршрут FR_M6_M2 уже существует")
                return
        
        route = FullRoute(
            name="М6 → М2 (через 1Т)",
            route_id="FR_M6_M2",
            arrows=[
                {
                    "arrow_number": "4",
                    "arrow_position": "plus",
                    "element": arrow_4,
                    "element_type": "arrow",
                    "element_name": "4",
                    "section": None
                },
                {
                    "arrow_number": "2",
                    "arrow_position": "plus",
                    "element": arrow_2,
                    "element_type": "arrow",
                    "element_name": "2",
                    "section": None
                }
            ],
            paths=[path_ts1],
            end_button="2-4"
        )
        
        self.routes.append(route)
        print(f"[FullRouteSystem] Создан маршрут М6→М2: {route.name}")
        return route

    @property
    def active_route(self):
        for routes in self.active_routes.values():
            if routes:
                return routes[0]
        return None

    def get_route_for_button(self, end_button: str,
                              arrow_number: str = None,
                              arrow_position: str = None):
        for route in self.routes:
            if end_button is not None and route.end_button != end_button:
                continue
            if arrow_number and not any(a.get("arrow_number") == arrow_number
                                        for a in route.arrows):
                continue
            if arrow_position and not any(a.get("arrow_position") == arrow_position
                                          for a in route.arrows):
                continue
            return route
        return None

    def create_route(self, end_button: str, arrows: List[dict], paths: List) -> FullRoute:
        arrow_keys = []
        for a in arrows:
            if a.get("element"):
                arrow_keys.append(("element", id(a.get("element"))))
            else:
                arrow_keys.append((a.get("arrow_number", ""), a.get("arrow_position", "")))
        arrow_keys = frozenset(arrow_keys)
        
        for existing in self.routes:
            if existing.end_button != end_button:
                continue
            existing_keys = []
            for a in existing.arrows:
                if a.get("element"):
                    existing_keys.append(("element", id(a.get("element"))))
                else:
                    existing_keys.append((a.get("arrow_number", ""), a.get("arrow_position", "")))
            existing_keys = frozenset(existing_keys)
            if existing_keys == arrow_keys:
                existing.paths = paths.copy()
                existing.arrows = [dict(a) for a in arrows]
                print(f"[FullRouteSystem] Обновлён маршрут: {existing.name}")
                return existing
        
        route_id = f"FR_{end_button}_{len(self.routes)}_{id(end_button)}"
        try:
            from route_integration import get_human_route_name
            name = get_human_route_name(route_id)
            if name == route_id:
                name_parts = []
                for a in arrows:
                    if a.get("element_type") != "arrow":
                        pass
                    else:
                        pos = "+" if a.get("arrow_position") == "plus" else "−"
                        name_parts.append(f"{a.get('arrow_number', '?')}{pos}")
                name = f"{', '.join(name_parts)} → {end_button}" if name_parts else f"Начальник пути {end_button}"
        except ImportError:
            name_parts = []
            for a in arrows:
                if a.get("element_type") != "arrow":
                    pass
                else:
                    pos = "+" if a.get("arrow_position") == "plus" else "−"
                    name_parts.append(f"{a.get('arrow_number', '?')}{pos}")
            name = f"{', '.join(name_parts)} → {end_button}" if name_parts else f"Начальник пути {end_button}"
        route = FullRoute(name, route_id, arrows, paths, end_button)
        self.routes.append(route)
        print(f"[FullRouteSystem] Создан маршрут: {name}")
        return route

    def get_routes_for_button(self, end_button: str) -> List[FullRoute]:
        return [r for r in self.routes if r.end_button == end_button]

    def has_route_for_button(self, end_button: str) -> bool:
        return any(r.end_button == end_button for r in self.routes)

    def is_active_for_button(self, end_button: str) -> bool:
        return bool(self.active_routes.get(end_button))

    def _clear_all_highlights_for_button(self, end_button: str):
        print(f"[FullRouteSystem] Сброс подсветки для кнопки {end_button}")
        
        if end_button in self.active_routes:
            old_routes = self.active_routes.pop(end_button, [])
            for old_route in old_routes:
                old_route.is_active = False
                old_route.unhighlight(self.ui_manager.canvas)
                if hasattr(self.ui_manager, 'clear_full_route_indicators'):
                    self.ui_manager.clear_full_route_indicators(old_route)
                print(f"[FullRouteSystem] Снята подсветка с маршрута {old_route.name}")
        
        self.ui_manager.set_route_button_state(end_button, False, None)
        
        active = getattr(self.ui_manager, '_active_routes', {})
        for route_name in list(active.keys()):
            if not route_name.startswith("LOG_"):
                print(f"[FullRouteSystem] Восстанавливаем подсветку активного маршрута: {route_name}")
                self.ui_manager.highlight_route_by_name(route_name, "green")

    def _immediate_reset_all_colors(self):
        from config import elements
        print("[FullRouteSystem] Немедленный сброс цветов всех элементов")
        for elem in elements:
            try:
                if elem.__class__.__name__ == 'PathElement':
                    if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                        elem.canvas.itemconfig(elem.line_ids[1], fill="black")
                elif hasattr(elem, 'arrow_type'):
                    if hasattr(elem, 'horizontal_fill_ids') and elem.horizontal_fill_ids:
                        for fill_id in elem.horizontal_fill_ids:
                            try:
                                elem.canvas.itemconfig(fill_id, fill="black")
                            except:
                                pass
                    if hasattr(elem, 'diagonal_fill_ids') and elem.diagonal_fill_ids:
                        for fill_id in elem.diagonal_fill_ids:
                            try:
                                elem.canvas.itemconfig(fill_id, fill="black")
                            except:
                                pass
                    if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                        try:
                            elem.canvas.itemconfig(elem.line_ids[1], fill="black")
                        except:
                            pass
            except Exception as e:
                pass

    def highlight_route_only(self, route_id: str, color: str = "green"):
        route_to_activate = None
        for route in self.routes:
            if route.route_id.startswith(route_id):
                route_to_activate = route
                break
        
        if not route_to_activate:
            print(f"[FullRouteSystem] Маршрут {route_id} не найден")
            return False
        
        print(f"[FullRouteSystem] Подсветка маршрута {route_to_activate.name} без сброса")
        
        route_to_activate.is_active = True
        route_to_activate._current_color = color
        route_to_activate._saved_colors.clear()
        
        route_to_activate.highlight(self.ui_manager.canvas)
        
        if hasattr(self.ui_manager, 'apply_full_route_indicators'):
            self.ui_manager.apply_full_route_indicators(route_to_activate)
        
        self.ui_manager.set_route_button_state(route_to_activate.end_button, True, color)
        
        return True

    def _set_arrows_for_route(self, route, callback=None):
        if not route:
            if callback:
                callback()
            return
        
        arrow_device_map = {
            "1": "1VK",
            "2": "2VK",
            "4": "4VK",
            "6": "6VK"
        }
        
        arrows_to_set = []
        for arrow_info in route.arrows:
            # Получаем элемент
            element = arrow_info.get("element")
            section = arrow_info.get("section")
            
            # Если элемент не найден, пытаемся найти по имени и секции
            if element is None:
                arrow_number = arrow_info.get("arrow_number", "")
                
                if arrow_number:
                    from config import elements
                    # Сначала ищем в указанной секции
                    if section:
                        for elem in section.elements:
                            if hasattr(elem, 'name') and elem.name == arrow_number and hasattr(elem, 'arrow_type'):
                                element = elem
                                break
                    
                    # Если не нашли в секции, ищем везде
                    if element is None:
                        for elem in elements:
                            if hasattr(elem, 'name') and elem.name == arrow_number and hasattr(elem, 'arrow_type'):
                                element = elem
                                break
            
            # Если элемент не найден, пропускаем
            if element is None:
                print(f"[FullRouteSystem] Элемент не найден: {arrow_info}")
                continue
            
            # Проверяем, является ли элемент стрелкой
            is_arrow = hasattr(element, 'arrow_type')
            arrow_number = arrow_info.get("arrow_number", "")
            arrow_position = arrow_info.get("arrow_position")
            
            if not arrow_position:
                print(f"[FullRouteSystem] Нет позиции для элемента {arrow_number}")
                continue
            
            # Если это стрелка, проверяем маппинг
            if is_arrow:
                if arrow_number in arrow_device_map:
                    device = arrow_device_map[arrow_number]
                    # Проверяем, не дублируется ли стрелка
                    duplicate = any(d[0] == device for d in arrows_to_set)
                    if not duplicate:
                        arrows_to_set.append((device, arrow_number, arrow_position))
                        sec_name = section.name if section else "без секции"
                        print(f"[FullRouteSystem] Добавлена стрелка {device} -> {arrow_position} (из {sec_name})")
                    else:
                        print(f"[FullRouteSystem] Стрелка {device} уже добавлена")
                else:
                    print(f"[FullRouteSystem] Стрелка {arrow_number} не найдена в device_map")
            else:
                # Не стрелка - пропускаем
                print(f"[FullRouteSystem] Пропускаем элемент {arrow_number} (не стрелка)")
                continue
        
        if not arrows_to_set:
            print(f"[FullRouteSystem] Нет стрелок для перевода в маршруте {route.name}")
            if callback:
                callback()
            return
        
        print(f"[FullRouteSystem] Перевод {len(arrows_to_set)} стрелок в маршруте {route.name}")
        for device, num, pos in arrows_to_set:
            print(f"[FullRouteSystem]   {device} -> {pos}")
        
        self._pending_arrows = {
            "total": len(arrows_to_set),
            "completed": 0,
            "callback": callback,
            "arrows": arrows_to_set,
            "current_index": 0
        }
        
        self._send_next_arrow(0)
    
    def _send_next_arrow(self, index):
        if not self._pending_arrows:
            print("[FullRouteSystem] _pending_arrows пуст, выходим")
            return
        
        pending = self._pending_arrows
        arrows = pending.get("arrows", [])
        
        if index >= len(arrows):
            print(f"[FullRouteSystem] Все {pending['total']} стрелок переведены")
            callback = pending.get("callback")
            self._pending_arrows = {}
            if callback:
                callback()
            return
        
        device, arrow_number, arrow_position = arrows[index]
        method = "MoveToPlus" if arrow_position == "plus" else "MoveToMinus"
        
        print(f"[FullRouteSystem] Перевод стрелки {device} -> {arrow_position} ({method}) (шаг {index+1}/{len(arrows)})")
        
        # Отправляем команду на сервер
        if hasattr(self.ui_manager, 'call_method_on_device'):
            # Сохраняем текущий индекс для проверки
            pending["current_index"] = index
            # Отправляем команду
            self.ui_manager.call_method_on_device(device, method)
            # Запускаем проверку состояния
            if hasattr(self.ui_manager, 'root'):
                self.ui_manager.root.after(500, lambda: self._check_arrow_state(device, arrow_number, arrow_position, index))
            else:
                import threading
                threading.Timer(0.5, lambda: self._check_arrow_state(device, arrow_number, arrow_position, index)).start()
        else:
            print(f"[FullRouteSystem] Нет доступа к call_method_on_device для перевода стрелки {device}")
            # Пропускаем эту стрелку и переходим к следующей
            self._send_next_arrow(index + 1)

    def _check_arrow_state(self, device, arrow_number, arrow_position, index, attempts=0):
        if not self._pending_arrows:
            print(f"[FullRouteSystem] _pending_arrows пуст, прекращаем проверку стрелки {device}")
            return
        
        # Проверяем, не изменился ли индекс (другая стрелка уже обрабатывается)
        if self._pending_arrows.get("current_index") != index:
            print(f"[FullRouteSystem] Индекс изменился, прекращаем проверку стрелки {device}")
            return
        
        # Проверяем состояние стрелки в UI
        button_num = arrow_number
        current_state = None
        is_moving = False
        is_no_control = False
        
        if hasattr(self.ui_manager, 'arrow_states'):
            if button_num in self.ui_manager.arrow_states:
                state_data = self.ui_manager.arrow_states[button_num]
                current_state = state_data.get("state")
                is_moving = state_data.get("state") == "moving"
                is_no_control = state_data.get("state") == "no_control"
        
        # Если состояние не определено, пробуем по визуальному классу
        if current_state is None and attempts > 0:
            if hasattr(self.ui_manager, 'arrow_bindings'):
                bound_arrow = self.ui_manager.arrow_bindings.get(button_num)
                if bound_arrow:
                    if hasattr(bound_arrow, 'arrow_type'):
                        visual_state = bound_arrow.arrow_type
                        if visual_state:
                            current_state = visual_state
        
        # Проверяем, остановилась ли стрелка
        is_stopped = False
        if not is_moving and not is_no_control:
            if current_state == arrow_position:
                is_stopped = True
                print(f"[FullRouteSystem] Стрелка {device} остановилась в положении {current_state}")
            elif current_state is not None:
                print(f"[FullRouteSystem] Стрелка {device} в состоянии {current_state}, ожидаем {arrow_position}")
            else:
                print(f"[FullRouteSystem] Стрелка {device} состояние не определено (attempt {attempts})")
        
        # Если стрелка готова, переходим к следующей
        if is_stopped:
            print(f"[FullRouteSystem] Стрелка {device} готова, переходим к следующей")
            if self._pending_arrows:
                if hasattr(self.ui_manager, 'root'):
                    self.ui_manager.root.after(100, lambda: self._send_next_arrow(index + 1))
                else:
                    self._send_next_arrow(index + 1)
            return
        
        # Таймаут после 60 попыток (30 секунд)
        if attempts >= 60:
            print(f"[FullRouteSystem] Таймаут ожидания стрелки {device} ({attempts} попыток), принудительно продолжаем")
            if self._pending_arrows:
                if hasattr(self.ui_manager, 'root'):
                    self.ui_manager.root.after(100, lambda: self._send_next_arrow(index + 1))
                else:
                    self._send_next_arrow(index + 1)
            return
        
        # Продолжаем проверку
        if hasattr(self.ui_manager, 'root'):
            self.ui_manager.root.after(500, lambda: self._check_arrow_state(
                device, arrow_number, arrow_position, index, attempts + 1
            ))
        else:
            import threading
            threading.Timer(0.5, lambda: self._check_arrow_state(
                device, arrow_number, arrow_position, index, attempts + 1
            )).start()

    def _apply_route_highlight(self, route, end_button):
        if not route:
            return
        
        print(f"[FullRouteSystem] Применение подсветки для маршрута {route.name} (с задержкой 150ms)")
        
        if not route._current_color:
            route._current_color = "green"
            print(f"[FullRouteSystem] Установлен ЖЁЛТЫЙ цвет для маршрута {route.name}")
        else:
            print(f"[FullRouteSystem] Используется цвет {route._current_color} для маршрута {route.name}")
        
        if hasattr(self.ui_manager, 'root'):
            self.ui_manager.root.after(3500, lambda: self._do_apply_route_highlight(route, end_button))
        else:
            import threading
            threading.Timer(3.5, lambda: self._do_apply_route_highlight(route, end_button)).start()

    def _do_apply_route_highlight(self, route, end_button):
        if not route:
            return
        
        print(f"[FullRouteSystem] Фактическое применение подсветки для маршрута {route.name}")
        
        route.is_active = True
        route._saved_colors.clear()
        self.active_routes[end_button] = [route]
        
        route.highlight(self.ui_manager.canvas)
        print(f"[FullRouteSystem] Подсветка путей и стрелок для {route.name}")
        
        if hasattr(self.ui_manager, 'apply_full_route_indicators'):
            self.ui_manager.apply_full_route_indicators(route)
        
        self.ui_manager.set_route_button_state(end_button, True, "green")
        
        if hasattr(self.ui_manager, 'root'):
            self.ui_manager.root.after(500, lambda: self._apply_signal_colors_for_route(route, end_button))
        else:
            import threading
            threading.Timer(0.5, lambda: self._apply_signal_colors_for_route(route, end_button)).start()
        
        print(f"[FullRouteSystem] Подсветка применена для маршрута {route.name}")

    def _log_operation(self, message: str, log_type: str = "info"):
        if hasattr(self.ui_manager, 'ws_client') and self.ui_manager.ws_client:
            log_message = f"LOG_{log_type.upper()}_{message}"
            if len(log_message) > 100:
                log_message = log_message[:97] + "..."
            self.ui_manager.ws_client.send_command("set_route", route=log_message)
        else:
            print(f"[LOG] {message}")
        
        if hasattr(self.ui_manager, 'logger'):
            self.ui_manager.logger.add_log(message, log_type)

    def _apply_signal_colors_for_route(self, route, end_button):
        if not route or not self.ui_manager:
            return
        
        route_id = route.route_id
        route_name = route.name
        
        print(f"[FullRouteSystem] Применение цветов сигналов для маршрута {route_id}")
        self._log_operation(f"Активация маршрута: {route_name}", "route")
        
        config = None
        for key in self.ROUTE_SIGNALS_CONFIG.keys():
            if route_id.startswith(key):
                config = self.ROUTE_SIGNALS_CONFIG[key]
                break
        
        if not config:
            print(f"[FullRouteSystem] Нет конфигурации сигналов для маршрута {route_id}")
            if route_id.startswith("FR_1_0") or route_id.startswith("FR_1_1"):
                self._set_train_signals_for_route(route_id)
                self._set_shunting_signals_for_route(route)
            return
        
        train_signals = config.get("train", {})
        for signal_name, color in train_signals.items():
            self._set_train_signal(signal_name, color)
        
        shunting_signals = config.get("shunting", {})
        for signal_name, color in shunting_signals.items():
            self._set_shunting_signal(signal_name, color)
        
        if train_signals:
            signals_str = ", ".join([f"{k}={v}" for k, v in train_signals.items()])
            self._log_operation(f"Поездные: {signals_str}", "signal")
        
        if shunting_signals:
            signals_str = ", ".join([f"{k}={v}" for k, v in shunting_signals.items()])
            self._log_operation(f"Маневровые: {signals_str}", "signal")

    def _set_train_signal(self, signal_name, color):
        ui = self.ui_manager
        signal = ui.train_signal_bindings.get(signal_name)
        if signal:
            ui.set_signal_color(signal, color, force=True)
            ui.train_signal_colors[signal_name] = color
            print(f"[FullRouteSystem] Поездной {signal_name} -> {color}")

    def _set_shunting_signal(self, signal_name, color):
        ui = self.ui_manager
        signal = ui.shunting_signal_bindings.get(signal_name)
        if signal:
            ui.set_signal_color(signal, color, force=True)
            ui.shunting_signal_colors[signal_name] = color
            print(f"[FullRouteSystem] Маневровый {signal_name} -> {color}")

    def _set_train_signals_for_route(self, route_id):
        ui = self.ui_manager
        
        signal_n = ui.train_signal_bindings.get("Н")
        if signal_n:
            ui.set_signal_color(signal_n, "green", force=True)
            ui.train_signal_colors["Н"] = "green"
            print(f"[FullRouteSystem] Поездной Н -> ЗЕЛЁНЫЙ")
        
        if route_id.startswith("FR_1_1"):
            signal_ch1 = ui.train_signal_bindings.get("Ч1")
            if signal_ch1:
                ui.set_signal_color(signal_ch1, "black", force=True)
                ui.train_signal_colors["Ч1"] = "black"
                print(f"[FullRouteSystem] Поездной Ч1 -> ЧЁРНЫЙ (конечный)")
            signal_ch2 = ui.train_signal_bindings.get("Ч2")
            if signal_ch2:
                ui.set_signal_color(signal_ch2, "red", force=True)
                ui.train_signal_colors["Ч2"] = "red"
        elif route_id.startswith("FR_1_0"):
            signal_ch2 = ui.train_signal_bindings.get("Ч2")
            if signal_ch2:
                ui.set_signal_color(signal_ch2, "black", force=True)
                ui.train_signal_colors["Ч2"] = "black"
                print(f"[FullRouteSystem] Поездной Ч2 -> ЧЁРНЫЙ (конечный)")
            signal_ch1 = ui.train_signal_bindings.get("Ч1")
            if signal_ch1:
                ui.set_signal_color(signal_ch1, "red", force=True)
                ui.train_signal_colors["Ч1"] = "red"

    def _set_shunting_signals_for_route(self, route):
        ui = self.ui_manager
        
        for signal_name in ["М1", "М2", "М4", "М6", "М8", "М10"]:
            self._set_shunting_signal(signal_name, "blue")
        
        for arrow_info in route.arrows:
            if arrow_info.get("element_type") != "arrow":
                continue
            
            arrow_number = arrow_info.get("arrow_number")
            arrow_position = arrow_info.get("arrow_position")
            
            if not arrow_number or not arrow_position:
                continue
            
            if arrow_number == "1":
                if arrow_position == "plus":
                    self._set_shunting_signal("М1", "black")
                    print(f"[FullRouteSystem] Стрелка 1 в плюс: М1=black")
                else:
                    self._set_shunting_signal("М1", "blue")
                    print(f"[FullRouteSystem] Стрелка 1 в минус: М1=blue")
            
            elif arrow_number == "2":
                if arrow_position == "plus":
                    self._set_shunting_signal("М2", "black")
                    print(f"[FullRouteSystem] Стрелка 2 в плюс: М2=black")
                else:
                    self._set_shunting_signal("М2", "blue")
                    print(f"[FullRouteSystem] Стрелка 2 в минус: М2=blue")
            
            elif arrow_number == "4":
                if arrow_position == "plus":
                    self._set_shunting_signal("М4", "black")
                    print(f"[FullRouteSystem] Стрелка 4 в плюс: М4=black")
                else:
                    self._set_shunting_signal("М4", "blue")
                    print(f"[FullRouteSystem] Стрелка 4 в минус: М4=blue")
            
            elif arrow_number == "6":
                if arrow_position == "plus":
                    self._set_shunting_signal("М8", "white")
                    print(f"[FullRouteSystem] Стрелка 6 в плюс: М8=white, М6=blue")
                else:
                    self._set_shunting_signal("М10", "white")
                    print(f"[FullRouteSystem] Стрелка 6 в минус: М10=white, М8=blue")

    def _set_shunting_signals_for_route_m6_m2(self, route):
        ui = self.ui_manager
        
        for signal_name in ["М1", "М2", "М4", "М6"]:
            self._set_shunting_signal(signal_name, "blue")
        
        self._set_shunting_signal("М6", "white")
        self._set_shunting_signal("М2", "white")
        
        print(f"[FullRouteSystem] Маршрут М6→М2: М6=white, М2=white")

    def _apply_routes_highlight(self, routes, end_button):
        if not routes:
            return
        
        print(f"[FullRouteSystem] Применение подсветки для {len(routes)} маршрутов (с задержкой 150ms)")
        
        if hasattr(self.ui_manager, 'root'):
            self.ui_manager.root.after(3500, lambda: self._do_apply_routes_highlight(routes, end_button))
        else:
            import threading
            threading.Timer(3.5, lambda: self._do_apply_routes_highlight(routes, end_button)).start()

    def _do_apply_routes_highlight(self, routes, end_button):
        if not routes:
            return
        
        print(f"[FullRouteSystem] Фактическое применение подсветки для {len(routes)} маршрутов")
        
        self.active_routes[end_button] = []
        for route in routes:
            if not route._current_color:
                route._current_color = "green"
                print(f"[FullRouteSystem] Установлен ЖЁЛТЫЙ цвет для маршрута {route.name}")
            
            route.is_active = True
            route._saved_colors.clear()
            self.active_routes[end_button].append(route)
            
            route.highlight(self.ui_manager.canvas)
            print(f"[FullRouteSystem] Подсветка путей и стрелок для {route.name}")
            
            if hasattr(self.ui_manager, 'apply_full_route_indicators'):
                self.ui_manager.apply_full_route_indicators(route)
        
        self.ui_manager.set_route_button_state(end_button, True, "green")
        
        if hasattr(self.ui_manager, 'root'):
            self.ui_manager.root.after(500, lambda: self._apply_signals_for_routes(routes, end_button))
        else:
            import threading
            threading.Timer(0.5, lambda: self._apply_signals_for_routes(routes, end_button)).start()

    def _apply_signals_for_routes(self, routes, end_button):
        if not routes:
            return
        
        print(f"[FullRouteSystem] Применение цветов сигналов для {len(routes)} маршрутов")
        
        for route in routes:
            if route.is_active:
                self._apply_signal_colors_for_route(route, end_button)

    def activate(self, end_button: str, route_id: str = None, color: str = "green", 
                 highlight_arrow: bool = True, skip_arrow_move: bool = False) -> bool:
      
        # Проверяем через менеджер блокировок
        if self.ui_manager and hasattr(self.ui_manager, 'lock_manager'):
            can_activate, reason = self.ui_manager.lock_manager.can_activate_route(route_id)
            if not can_activate:
                print(f"[FullRouteSystem] {reason}")
                if hasattr(self.ui_manager, 'show_notification'):
                    self.ui_manager.show_notification(f"{reason}", "error")
                return False
        
        if route_id:
            route_to_activate = None
            for route in self.routes:
                if route.route_id.startswith(route_id):
                    route_to_activate = route
                    break
            
            if not route_to_activate:
                print(f"[FullRouteSystem] Маршрут {route_id} не найден")
                return False
            
            # Сначала снимаем старую блокировку, если нужно
            if self.ui_manager and hasattr(self.ui_manager, 'lock_manager'):
                active_group = self.ui_manager.lock_manager.active_group_id
                new_group = self.ui_manager.lock_manager.get_route_group(route_id)
                
                # Если группы разные, снимаем старую блокировку
                if active_group and new_group and active_group != new_group:
                    print(f"[FullRouteSystem] Смена группы: {active_group} → {new_group}")
                    self.ui_manager.lock_manager.deactivate_current()
                    # Также снимаем подсветку старого маршрута
                    for btn, routes in list(self.active_routes.items()):
                        for r in routes:
                            if not r.route_id.startswith(route_id):
                                r.unhighlight(self.ui_manager.canvas)
                        # Удаляем старые активные маршруты
                        if btn != end_button:
                            self.active_routes.pop(btn, None)
                            self.ui_manager.set_route_button_state(btn, False, None)
            
            print(f"[FullRouteSystem] Активация маршрута {route_to_activate.name} (skip_arrow_move={skip_arrow_move})")
            
            self._clear_all_highlights_for_button(end_button)
            
            route_to_activate._current_color = color if color else "green"
            
            if skip_arrow_move:
                # При восстановлении состояния стрелки уже в нужном положении —
                # только подсвечиваем маршрут без физического перевода стрелок.
                self._apply_route_highlight(route_to_activate, end_button)
            else:
                self._set_arrows_for_route(
                    route_to_activate,
                    callback=lambda: self._apply_route_highlight(route_to_activate, end_button)
                )
            
            return True
        
        else:
            routes = self.get_routes_for_button(end_button)
            if not routes:
                print(f"[FullRouteSystem] Нет маршрутов для кнопки {end_button}")
                return False
            
            print(f"[FullRouteSystem] Активация {len(routes)} маршрутов для {end_button}")
            
            self._clear_all_highlights_for_button(end_button)
            
            for route in routes:
                route._current_color = color if color else "green"
            
            all_arrows = []
            for route in routes:
                for arrow_info in route.arrows:
                    if arrow_info.get("element_type") == "arrow":
                        arrow_number = arrow_info.get("arrow_number")
                        if arrow_number in ["1", "2", "4", "6"]:
                            all_arrows.append({
                                "arrow_number": arrow_number,
                                "arrow_position": arrow_info.get("arrow_position"),
                                "route": route
                            })
            
            if all_arrows and not skip_arrow_move:
                self._set_all_arrows_for_routes(
                    routes,
                    callback=lambda: self._apply_routes_highlight(routes, end_button)
                )
            else:
                self._apply_routes_highlight(routes, end_button)
            
            return True

    def _set_all_arrows_for_routes(self, routes, callback=None):
        arrow_device_map = {
            "1": "1VK",
            "2": "2VK",
            "4": "4VK",
            "6": "6VK"
        }
        
        arrows_to_set = []
        seen = set()
        for route in routes:
            for arrow_info in route.arrows:
                if arrow_info.get("element_type") != "arrow":
                    continue
                
                arrow_number = arrow_info.get("arrow_number")
                arrow_position = arrow_info.get("arrow_position")
                
                if not arrow_number or not arrow_position:
                    continue
                
                if arrow_number not in arrow_device_map:
                    print(f"[FullRouteSystem] Пропускаем элемент {arrow_number} (не является стрелкой)")
                    continue
                
                key = (arrow_number, arrow_position)
                if key in seen:
                    continue
                seen.add(key)
                
                device = arrow_device_map.get(arrow_number)
                arrows_to_set.append((device, arrow_number, arrow_position))
        
        if not arrows_to_set:
            print(f"[FullRouteSystem] Нет стрелок для перевода")
            if callback:
                callback()
            return
        
        print(f"[FullRouteSystem] Перевод {len(arrows_to_set)} стрелок")
        
        self._pending_arrows = {
            "total": len(arrows_to_set),
            "completed": 0,
            "callback": callback,
            "arrows": arrows_to_set,
            "current_index": 0
        }
        
        self._send_next_arrow(0)

    def deactivate(self, end_button: str):

        routes = self.active_routes.pop(end_button, [])
        for route in routes:
            route.is_active = False
            route.unhighlight(self.ui_manager.canvas)
            
            # ===== Принудительный сброс цветов путей в ЧЁРНЫЙ =====
            for path in route.paths:
                if hasattr(path, 'line_ids') and len(path.line_ids) >= 2:
                    try:
                        path.canvas.itemconfig(path.line_ids[1], fill='black')
                    except:
                        pass
            
            if hasattr(self.ui_manager, 'clear_full_route_indicators'):
                self.ui_manager.clear_full_route_indicators(route)
        
        if routes:
            self.ui_manager.set_route_button_state(end_button, False, None)
            
            # Снимаем блокировку через менеджер
            if hasattr(self.ui_manager, 'lock_manager'):
                self.ui_manager.lock_manager.deactivate_current()
            
            print(f"[FullRouteSystem] Деактивированы маршруты кнопки {end_button}")
            
            # Обновляем состояние кнопок
            if hasattr(self.ui_manager, 'update_route_buttons_state'):
                self.ui_manager.update_route_buttons_state()

    def deactivate_by_route_id(self, route_id: str) -> bool:

        for btn, routes in list(self.active_routes.items()):
            for route in routes:
                if route.route_id == route_id:
                    route.is_active = False
                    route.unhighlight(self.ui_manager.canvas)
                    
                    # ===== Принудительный сброс цветов путей в ЧЁРНЫЙ =====
                    for path in route.paths:
                        if hasattr(path, 'line_ids') and len(path.line_ids) >= 2:
                            try:
                                path.canvas.itemconfig(path.line_ids[1], fill='black')
                            except:
                                pass
                    
                    if hasattr(self.ui_manager, 'clear_full_route_indicators'):
                        self.ui_manager.clear_full_route_indicators(route)
                    self.active_routes[btn].remove(route)
                    if not self.active_routes[btn]:
                        del self.active_routes[btn]
                        self.ui_manager.set_route_button_state(btn, False, None)
                    print(f"[FullRouteSystem] Деактивирован маршрут по ID: {route.name}")
                    return True
        return False

    def deactivate_current(self):
        self.deactivate_all()

    def deactivate_for_arrow(self, arrow_number: str):
        buttons = []
        for btn, routes in self.active_routes.items():
            for route in routes:
                if any(a.get("arrow_number") == arrow_number for a in route.arrows):
                    buttons.append(btn)
                    break
        for btn in buttons:
            self.deactivate(btn)

    def deactivate_all(self):
        for btn in list(self.active_routes.keys()):
            self.deactivate(btn)

    def reset_all_highlights(self):
        self.deactivate_all()
        for route in self.routes:
            route.unhighlight(self.ui_manager.canvas)

    def get_all_active_routes(self) -> List[FullRoute]:
        result = []
        for routes in self.active_routes.values():
            result.extend(routes)
        return result

    def get_active_route_by_id(self, route_id: str) -> Optional[FullRoute]:
        
        for routes in self.active_routes.values():
            for route in routes:
                if route.route_id == route_id:
                    return route
        return None

    def remove_all_routes(self):
        self.deactivate_all()
        self.routes.clear()
        print("[FullRouteSystem] Все полные маршруты удалены")

    def is_arrow_in_active_full_route(self, arrow_number: str) -> bool:
        for routes in self.active_routes.values():
            for route in routes:
                for arrow_info in route.arrows:
                    if arrow_info.get("arrow_number") == arrow_number:
                        return True
        return False

    def update_arrow_element(self, arrow_number: str, new_element):
        
        updated_count = 0
        for route in self.routes:
            for arrow_info in route.arrows:
                if arrow_info.get("arrow_number") == arrow_number:
                    arrow_info["element"] = new_element
                    updated_count += 1
                    print(f"[FullRouteSystem] Обновлён элемент для стрелки {arrow_number} в маршруте {route.name}")
        
        # Обновляем активные маршруты
        for routes in self.active_routes.values():
            for route in routes:
                for arrow_info in route.arrows:
                    if arrow_info.get("arrow_number") == arrow_number:
                        arrow_info["element"] = new_element
        
        return updated_count

    def set_route_color(self, end_button: str, color: str):
        for route in self.get_routes_for_button(end_button):
            route.set_highlight_color(color)
        if self.is_active_for_button(end_button):
            self.ui_manager.set_route_button_state(end_button, True, color)

    def to_dict(self) -> List[dict]:
        return [r.to_dict() for r in self.routes]

    def from_dict(self, data: List[dict], elements_list, sections_list):
        self.routes.clear()
        self.active_routes.clear()
        for rd in data:
            route = FullRoute.from_dict(rd, elements_list, sections_list)
            self.routes.append(route)
        print(f"[FullRouteSystem] Восстановлено {len(self.routes)} полных маршрутов")