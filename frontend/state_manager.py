import json
from typing import Dict, Any, Optional
from datetime import datetime
from config import elements, sections
import os
import sys


class StateManager:
    
    def __init__(self):
        self.snapshot: Dict[str, Any] = {}
        self.last_known_state: Dict[str, Any] = {}
        self._has_saved_state = False
        self._server_was_running = False
        self._state_file_path = None
        self._server_started = False  # Новый флаг: был ли сервер запущен в этой сессии
        self._server_session_id: str = ""  # ID сессии сервера (из init-пакета)
        
    def _get_state_file_path(self) -> str:
        
        if self._state_file_path:
            return self._state_file_path
        
        try:
            if getattr(sys, 'frozen', False):
                base_dir = os.path.dirname(sys.executable)
            else:
                base_dir = os.getcwd()
            
            self._state_file_path = os.path.join(base_dir, "ui_state_backup.json")
            return self._state_file_path
        except:
            return "ui_state_backup.json"
    
    def save_state(self, ui_manager, server_was_running: bool = True) -> None:
        """Сохраняет текущее состояние UI"""
        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "server_was_running": server_was_running,
            "server_started": self._server_started,
            "server_session_id": self._server_session_id,
            "arrow_states": {},
            "train_signal_colors": {},
            "shunting_signal_colors": {},
            "signal_colors": {},
            "path_colors": {},
            "section_colors": {},
            "active_routes": {},
            "full_active_routes": [],
            "device_states": {},
            "no_control_arrows": [],
            "moving_arrows": [],
            "signal_bindings": {},
            # СОХРАНЯЕМ БЛОКИРОВКУ 
            "lock_info": None
        }
        
        # 1. Сохраняем состояния стрелок
        if hasattr(ui_manager, 'arrow_states'):
            for btn, data in ui_manager.arrow_states.items():
                state = data.get("state")
                if state == "moving":
                    continue
                snapshot["arrow_states"][btn] = {
                    "state": state,
                    "controls_disabled": data.get("controls_disabled", False)
                }
                if state == "no_control":
                    snapshot["no_control_arrows"].append(btn)
        
        # 2. Сохраняем цвета поездных сигналов 
        if hasattr(ui_manager, 'train_signal_colors'):
            snapshot["train_signal_colors"] = ui_manager.train_signal_colors.copy()
        
        # 3. Сохраняем цвета маневровых сигналов 
        if hasattr(ui_manager, 'shunting_signal_colors'):
            snapshot["shunting_signal_colors"] = ui_manager.shunting_signal_colors.copy()
        
        # 4. Сохраняем цвета ВСЕХ сигналов 
        for elem in elements:
            if hasattr(elem, 'current_color') and hasattr(elem, 'name') and elem.name:
                signal_name = elem.name
                snapshot["signal_colors"][signal_name] = elem.current_color
                print(f"[StateManager] Сохранён цвет сигнала {signal_name} -> {elem.current_color}")
        
        # 5. Сохраняем цвета путей 
        for elem in elements:
            if elem.__class__.__name__ == 'PathElement':
                if hasattr(elem, 'name') and elem.name:
                    path_name = elem.name
                    if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                        try:
                            color = elem.canvas.itemcget(elem.line_ids[1], "fill")
                            snapshot["path_colors"][path_name] = color
                            print(f"[StateManager] Сохранён цвет пути {path_name} -> {color}")
                        except:
                            pass
                    if hasattr(elem, 'text_id') and elem.text_id:
                        try:
                            text_color = elem.canvas.itemcget(elem.text_id, "fill")
                            snapshot["path_colors"][f"{path_name}_text"] = text_color
                        except:
                            pass
        
        # 6. Сохраняем цвета секций 
        for section in sections:
            if hasattr(section, 'name') and section.name:
                section_name = section.name
                if hasattr(section, 'section_text_id') and section.section_text_id:
                    try:
                        color = section.canvas.itemcget(section.section_text_id, "fill")
                        snapshot["section_colors"][section_name] = color
                        print(f"[StateManager] Сохранён цвет секции {section_name} -> {color}")
                    except:
                        pass
                if hasattr(section, 'fill_color'):
                    snapshot["section_colors"][f"{section_name}_fill"] = section.fill_color
        
        # 7. Сохраняем привязки сигналов 
        if hasattr(ui_manager, 'train_signal_bindings'):
            for btn, signal in ui_manager.train_signal_bindings.items():
                if signal and hasattr(signal, 'name'):
                    snapshot["signal_bindings"][f"train_{btn}"] = signal.name
        
        if hasattr(ui_manager, 'shunting_signal_bindings'):
            for btn, signal in ui_manager.shunting_signal_bindings.items():
                if signal and hasattr(signal, 'name'):
                    snapshot["signal_bindings"][f"shunting_{btn}"] = signal.name
        
        # 8. Сохраняем активные маршруты (ТОЛЬКО реальные, не логи) 
        if hasattr(ui_manager, '_active_routes'):
            real_routes = []
            for route_name in ui_manager._active_routes.keys():
                if not route_name.startswith("LOG_"):
                    real_routes.append(route_name)
            snapshot["active_routes"] = real_routes
        
        # 9. Сохраняем активные полные маршруты 
        if hasattr(ui_manager, 'full_route_system'):
            for btn, routes in ui_manager.full_route_system.active_routes.items():
                for route in routes:
                    snapshot["full_active_routes"].append({
                        "end_button": btn,
                        "route_id": route.route_id,
                        "color": route._current_color
                    })
        
        # 10. Сохраняем состояния устройств 
        if hasattr(ui_manager, '_pending_maneuver_states'):
            snapshot["device_states"] = ui_manager._pending_maneuver_states.copy()
        
        # 11. СОХРАНЯЕМ БЛОКИРОВКУ 
        if hasattr(ui_manager, 'lock_manager'):
            lock_manager = ui_manager.lock_manager
            if lock_manager.active_route_id is not None:
                snapshot["lock_info"] = {
                    "route_id": lock_manager.active_route_id,
                    "route_name": lock_manager.active_route.name if lock_manager.active_route else "",
                    "group_id": lock_manager.active_group_id if lock_manager.active_group_id else "",
                    "locked_switches": lock_manager.active_lock.locked_switches if lock_manager.active_lock else []
                }
                print(f"[StateManager] Сохранена блокировка: {lock_manager.active_route_id}")
        
        self.snapshot = snapshot
        self._has_saved_state = True
        self._server_was_running = server_was_running
        
        # Сохраняем в файл (ВСЕГДА, даже если сервер остановлен)
        self._save_to_file(snapshot)
        
        print(f"[StateManager] Сохранено состояние (сервер был {'запущен' if server_was_running else 'остановлен'}): "
              f"{len(snapshot['arrow_states'])} стрелок, "
              f"{len(snapshot['train_signal_colors'])} поездных, "
              f"{len(snapshot['shunting_signal_colors'])} маневровых, "
              f"{len(snapshot['signal_colors'])} сигналов, "
              f"{len(snapshot['path_colors'])} путей, "
              f"{len(snapshot['section_colors'])} секций")
    
    def restore_state(self, ui_manager, force_restore: bool = False) -> bool:

        # Загружаем из файла если нет в памяти
        if not self._has_saved_state and not self.snapshot:
            self.snapshot = self._load_from_file()
            if not self.snapshot:
                print("[StateManager] Нет сохранённого состояния")
                return False
        
        snapshot = self.snapshot
        
        # Главная проверка: session_id 
        # Если сервер был перезапущен — session_id не совпадёт, восстанавливать нельзя.
        saved_session_id = snapshot.get("server_session_id", "")
        current_session_id = self._server_session_id
        
        if not force_restore:
            if not saved_session_id or not current_session_id:
                print("[StateManager] ⚠️ session_id отсутствует. Состояние НЕ восстанавливается.")
                self._delete_file()
                return False
            
            if saved_session_id != current_session_id:
                print(f"[StateManager] ⚠️ session_id изменился ({saved_session_id[:8]}… → {current_session_id[:8]}…). "
                      f"Сервер был перезапущен. Состояние НЕ восстанавливается.")
                self.clear_state()
                return False
        
        # Для force_restore (старт приложения без переподключения) тоже проверяем session_id,
        # но только если current_session_id уже известен (после первого подключения).
        if force_restore and current_session_id and saved_session_id:
            if saved_session_id != current_session_id:
                print(f"[StateManager] ⚠️ force_restore: session_id изменился. Состояние НЕ восстанавливается.")
                self.clear_state()
                return False
        
        print(f"[StateManager] ✅ session_id совпадает ({current_session_id[:8] if current_session_id else 'N/A'}…). "
              f"Восстановление разрешено.")
        print(f"[StateManager] Восстановление состояния от {snapshot.get('timestamp', 'неизвестно')}")
        
        restored_count = 0
        
        # 1. Восстанавливаем цвета поездных сигналов 
        if "train_signal_colors" in snapshot:
            for btn, color in snapshot["train_signal_colors"].items():
                if hasattr(ui_manager, 'train_signal_bindings'):
                    signal = ui_manager.train_signal_bindings.get(btn)
                    if signal and signal in elements:
                        ui_manager.set_signal_color(signal, color, force=True)
                        ui_manager.train_signal_colors[btn] = color
                        restored_count += 1
                        print(f"[StateManager] Восстановлен поездной {btn} -> {color}")
                    else:
                        print(f"[StateManager] Сигнал {btn} не найден на схеме, пропускаем")
        
        # 2. Восстанавливаем цвета маневровых сигналов 
        if "shunting_signal_colors" in snapshot:
            for btn, color in snapshot["shunting_signal_colors"].items():
                if hasattr(ui_manager, 'shunting_signal_bindings'):
                    signal = ui_manager.shunting_signal_bindings.get(btn)
                    if signal and signal in elements:
                        ui_manager.set_signal_color(signal, color, force=True)
                        ui_manager.shunting_signal_colors[btn] = color
                        restored_count += 1
                        print(f"[StateManager] Восстановлен маневровый {btn} -> {color}")
                    else:
                        print(f"[StateManager] Сигнал {btn} не найден на схеме, пропускаем")
        
        # 3. Восстанавливаем цвета ВСЕХ сигналов 
        if "signal_colors" in snapshot:
            for signal_name, color in snapshot["signal_colors"].items():
                for elem in elements:
                    if hasattr(elem, 'name') and elem.name == signal_name:
                        if hasattr(elem, 'current_color'):
                            # Проверяем, не привязан ли сигнал к кнопке
                            is_bound = False
                            if hasattr(ui_manager, 'train_signal_bindings'):
                                for btn, s in ui_manager.train_signal_bindings.items():
                                    if s == elem:
                                        is_bound = True
                                        break
                            if not is_bound and hasattr(ui_manager, 'shunting_signal_bindings'):
                                for btn, s in ui_manager.shunting_signal_bindings.items():
                                    if s == elem:
                                        is_bound = True
                                        break
                            
                            if not is_bound:
                                ui_manager.set_signal_color(elem, color, force=True)
                                restored_count += 1
                                print(f"[StateManager] Восстановлен цвет непривязанного сигнала {signal_name} -> {color}")
                        break
        
        # 4. Восстанавливаем цвета путей 
        if "path_colors" in snapshot:
            for path_name, color in snapshot["path_colors"].items():
                if path_name.endswith("_text"):
                    continue
                for elem in elements:
                    if elem.__class__.__name__ == 'PathElement':
                        if hasattr(elem, 'name') and elem.name == path_name:
                            if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                                try:
                                    elem.canvas.itemconfig(elem.line_ids[1], fill=color)
                                    restored_count += 1
                                    print(f"[StateManager] Восстановлен цвет пути {path_name} -> {color}")
                                except:
                                    pass
                            break
        
        # 5. Восстанавливаем цвета секций 
        if "section_colors" in snapshot:
            for section_name, color in snapshot["section_colors"].items():
                if section_name.endswith("_fill"):
                    continue
                for section in sections:
                    if hasattr(section, 'name') and section.name == section_name:
                        if hasattr(section, 'section_text_id') and section.section_text_id:
                            try:
                                section.canvas.itemconfig(section.section_text_id, fill=color)
                                restored_count += 1
                                print(f"[StateManager] Восстановлен цвет секции {section_name} -> {color}")
                            except:
                                pass
                        break
        
        # 6. Восстанавливаем состояния стрелок 
        if "arrow_states" in snapshot:
            for btn, data in snapshot["arrow_states"].items():
                state = data.get("state")
                controls_disabled = data.get("controls_disabled", False)
                if state and state != "moving":
                    if hasattr(ui_manager, 'arrow_bindings'):
                        arrow = ui_manager.arrow_bindings.get(btn)
                        if arrow:
                            print(f"[StateManager] Восстановление стрелки {btn} -> {state}")
                            
                            # Применяем состояние
                            ui_manager._apply_arrow_state(btn, state)
                            ui_manager._sync_arrow_visual(btn, state)
                            ui_manager.set_indicator_state(btn, state)
                            ui_manager.update_rect_indicator_color(btn)
                            
                            if controls_disabled:
                                ui_manager._disable_arrow_controls(btn, True)
                            
                            restored_count += 1
                            print(f"[StateManager] Стрелка {btn} восстановлена в состояние {state}")
                        else:
                            print(f"[StateManager] Стрелка {btn} не найдена в arrow_bindings, пропускаем")
        
        # 7. Восстанавливаем "Нет контроля" 
        if "no_control_arrows" in snapshot:
            for btn in snapshot["no_control_arrows"]:
                if hasattr(ui_manager, 'arrow_bindings'):
                    arrow = ui_manager.arrow_bindings.get(btn)
                    if arrow and arrow in elements:
                        ui_manager._apply_no_control_state(btn)
                        restored_count += 1
                        print(f"[StateManager] Восстановлен 'Нет контроля' для стрелки {btn}")
                    else:
                        print(f"[StateManager] Стрелка {btn} не найдена на схеме, пропускаем")
        
        # 8. ВОССТАНАВЛИВАЕМ БЛОКИРОВКУ 
        if "lock_info" in snapshot and snapshot["lock_info"]:
            lock_info = snapshot["lock_info"]
            if hasattr(ui_manager, 'lock_manager'):
                lock_manager = ui_manager.lock_manager
                route_id = lock_info.get("route_id")
                route_name = lock_info.get("route_name", "")
                group_id = lock_info.get("group_id", "")
                locked_switches = lock_info.get("locked_switches", [])
                
                # Находим маршрут в full_route_system
                route = None
                if hasattr(ui_manager, 'full_route_system'):
                    for r in ui_manager.full_route_system.routes:
                        if r.route_id == route_id:
                            route = r
                            break
                
                if route:
                    # Восстанавливаем через специальный метод lock_manager
                    lock_manager.restore_lock(route_id, route_name, group_id, locked_switches)
                    restored_count += 1
                    print(f"[StateManager] Восстановлена блокировка для маршрута {route_name}")
                else:
                    print(f"[StateManager] Маршрут {route_id} не найден для восстановления блокировки")
        
        # 9. Активные маршруты НЕ восстанавливаем 
        # Подсветка маршрутов восстанавливается только через сервер.
        
        # 10. Активные полные маршруты НЕ восстанавливаем 
        # Маршруты восстанавливаются только через сервер (set_route).
        
        # 11. Обновляем UI кнопки 
        ui_manager.update_train_buttons_colors()
        ui_manager.update_shunting_buttons_colors()
        ui_manager.update_invite_buttons_colors()
        
        print(f"[StateManager] Восстановлено {restored_count} элементов состояния")
        return restored_count > 0
    
    def update_from_server(self, state_data: Dict) -> None:
        
        self.last_known_state = state_data.copy()
        
        if "server_state" in state_data:
            server_state = state_data["server_state"]
            for device_name, attrs in server_state.items():
                if device_name in ["1VK", "2VK", "4VK", "6VK"]:
                    button_num = device_name[0]
                    if "SensorPlus" in attrs and attrs["SensorPlus"]:
                        self.snapshot.setdefault("arrow_states", {})[button_num] = {
                            "state": "plus",
                            "controls_disabled": False
                        }
                    elif "SensorMinus" in attrs and attrs["SensorMinus"]:
                        self.snapshot.setdefault("arrow_states", {})[button_num] = {
                            "state": "minus",
                            "controls_disabled": False
                        }
                    if "NoControl" in attrs and attrs["NoControl"]:
                        self.snapshot.setdefault("arrow_states", {})[button_num] = {
                            "state": "no_control",
                            "controls_disabled": True
                        }
                
                if device_name in ["N", "CH1", "CH2"]:
                    schema_name = self._server_to_schema(device_name)
                    if "IsOpen" in attrs and attrs["IsOpen"]:
                        self.snapshot.setdefault("signal_colors", {})[schema_name] = "green"
                    elif "IsOpen" in attrs and not attrs["IsOpen"]:
                        self.snapshot.setdefault("signal_colors", {})[schema_name] = "red"
                
                if device_name in ["M1", "M2", "M4", "M6", "M8", "M10"]:
                    schema_name = self._server_to_schema(device_name)
                    if attrs.get("IsShuntingActive", False) or attrs.get("WhiteActive", False):
                        self.snapshot.setdefault("signal_colors", {})[schema_name] = "white"
                    elif attrs.get("IsCallOnActive", False) or attrs.get("BlueActive", False):
                        self.snapshot.setdefault("signal_colors", {})[schema_name] = "white_blink"
                    elif not attrs.get("IsOpen", True):
                        self.snapshot.setdefault("signal_colors", {})[schema_name] = "blue"
                    else:
                        self.snapshot.setdefault("signal_colors", {})[schema_name] = "black"
    
    def _server_to_schema(self, server_name: str) -> str:
        mapping = {
            "N": "Н",
            "CH1": "Ч1",
            "CH2": "Ч2",
            "M1": "М1",
            "M2": "М2",
            "M4": "М4",
            "M6": "М6",
            "M8": "М8",
            "M10": "М10"
        }
        return mapping.get(server_name, server_name)
    
    def clear_state(self) -> None:
        
        self.snapshot = {}
        self.last_known_state = {}
        self._has_saved_state = False
        self._server_was_running = False
        self._server_started = False
        self._delete_file()
        print("[StateManager] Состояние очищено (сервер остановлен)")
    
    def set_server_running(self, running: bool) -> None:
    
        self._server_was_running = running
        if running:
            self._server_started = True
    
    def set_server_session_id(self, session_id: str) -> None:

        old_id = self._server_session_id
        self._server_session_id = session_id
        if old_id and old_id != session_id:
            print(f"[StateManager] ⚠️ Обнаружен новый session_id сервера → очищаем сохранённое состояние")
            self.clear_state()
        else:
            print(f"[StateManager] session_id установлен: {session_id[:8]}…")
    
    def is_server_running(self) -> bool:
        
        return self._server_was_running
    
    def reset_server_started(self) -> None:
        
        self._server_started = False
    
    def _save_to_file(self, data: Dict) -> None:
        import os
        try:
            filepath = self._get_state_file_path()
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"[StateManager] Состояние сохранено в {filepath}")
        except Exception as e:
            print(f"[StateManager] Ошибка сохранения в файл: {e}")
    
    def _load_from_file(self) -> Dict:
        import os
        try:
            filepath = self._get_state_file_path()
            if os.path.exists(filepath):
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self._has_saved_state = True
                    self._server_was_running = data.get("server_was_running", False)
                    self._server_started = data.get("server_started", False)
                    saved_session_id = data.get("server_session_id", "")
                    if saved_session_id:
                        self._server_session_id = saved_session_id
                    print(f"[StateManager] Загружено состояние из файла {filepath}")
                    print(f"[StateManager] Сервер при сохранении: {'запущен' if self._server_was_running else 'остановлен'}")
                    print(f"[StateManager] Сервер был запущен в сессии: {self._server_started}")
                    print(f"[StateManager] session_id из файла: {saved_session_id[:8] if saved_session_id else 'N/A'}…")
                    return data
        except Exception as e:
            print(f"[StateManager] Ошибка загрузки из файла: {e}")
        return {}
    
    def _delete_file(self) -> None:
        import os
        try:
            filepath = self._get_state_file_path()
            if os.path.exists(filepath):
                os.remove(filepath)
                print(f"[StateManager] Файл состояния удалён: {filepath}")
        except:
            pass