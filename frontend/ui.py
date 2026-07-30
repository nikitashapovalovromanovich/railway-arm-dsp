import tkinter as tk
from tkinter import simpledialog, messagebox, ttk
from draggable import DraggableMixin
from config import (
    elements, sections, deleted_elements, 
    next_arrow_pos, next_path_pos, next_signal_pos, next_station_pos, next_buffer_pos, next_text_pos,
    GRID_SPACING, root
)
from animation import active_animations, stop_animation_for_arrow, transform_arrow
from file_ops import save_schema, load_schema, clear_schema
from section import Section
from path import PathElement
from signals import SingleSignal, SingleSignalMirrored, DoubleSignal, DoubleSignalMirrored
from station_label import StationLabel
from buffer_stop import BufferStop, BufferStopMirrored
from text_label import TextLabel
from clock_widget import ClockWidget
from arrows_plus import *
from arrows_minus import *
from route_system import RouteSystem, RouteStatus
from full_route_system import FullRouteSystem, FullRoute
from route_integration import RouteIntegration, get_human_route_name
from ws_client import WebSocketClient
from state_manager import StateManager
from route_lock_manager import RouteLockManager
from typing import List, Dict, Optional


class UIManager:
    def __init__(self, root_window, canvas, bottom_panel):
        self.root = root_window
        self.canvas = canvas
        self.bottom_panel = bottom_panel
        import config as _cfg
        _cfg._ui_manager_ref = self
        
        # НОВЫЙ КОД: StateManager 
        self.state_manager = StateManager()
        self._state_restored = False
        
        # Загружаем сохранённое состояние при старте
        self.root.after(500, self._load_saved_state_on_start)
        
        # Флаг блокировки UI - по умолчанию заблокировано
        self.ui_locked = True
        self._lock_overlay = None
        
        self.indicators = {}
        self.active_button = None
        self.section_creation_mode = False
        self.selected_for_section = []
        self.engineer_panel_visible = False
        self.move_schema_mode = False
        self.schema_drag_data = {"x": 0, "y": 0, "active": False}
        self.panel_collapsed = False
        self.route_editor_mode = False
        self.selected_paths_for_route = []
        self.selected_section_for_route = None
        self.selected_arrow_for_route = None
        self.selected_end_button = None
        self.selected_position = None
        
        self.ws_client = None
        self.connection_status = False
        self._skip_next_save = False  # Блокировка сохранения при штатном завершении сервера
        
        self.device_mapping = {
            "1": "1VK", "2": "2VK", "4": "4VK", "6": "6VK",
            "Н": "N", "Ч1": "CH1", "Ч2": "CH2",
            "М1": "M1", "М2": "M2", "М4": "M4",
            "М6": "M6", "М8": "M8", "М10": "M10",
        }
        
        self.server_to_schema = {
            "N": "Н", "CH1": "Ч1", "CH2": "Ч2",
            "M1": "М1", "M2": "М2", "M4": "М4", 
            "M6": "М6", "M8": "М8", "M10": "М10"
        }
        
        self.route_mapping = {
            "Н": {
                "Ч1": "N_CH1",
                "Ч2": "N_CH2"
            },
            "М2": {
                "М4": "M2_M4",
                "М6": "M2_M6",
                "М8": "M2_M8",
                "М10": "M2_M10"
            },
            "М6": {
                "М2": "M6_M2"
            }
        }
        print(f"[UI] route_mapping инициализирован: {self.route_mapping}")
        
        self.selected_route_start = None
        self.selected_route_end = None
        
        self.top_arrows_big = {}
        self.top_arrows_small_left = {}
        self.top_arrows_small_right = {}
        self.top_arrows_rect = {}
        self.arrow_states = {}
        
        self.arrow_bindings = {"1": None, "2": None, "4": None, "6": None}
        self.arrow_positions = {"1": None, "2": None, "4": None, "6": None}
        
        self.train_signal_bindings = {"Н": None, "Ч1": None, "Ч2": None}
        self.train_signal_colors = {"Н": "red", "Ч1": "red", "Ч2": "red"}
        
        self.invite_signal_bindings = {"Н": None, "Ч1": None, "Ч2": None}
        self.invite_states = {}  # Храним состояния пригласительных сигналов
        self.invite_blink_ids = {}  # Храним ID анимации мигания
        
        # Инициализируем состояния пригласительных сигналов
        for btn_name in ["Н", "Ч1", "Ч2"]:
            self.invite_states[btn_name] = {
                "active": False,
                "blink_id": None
            }
        
        self.shunting_signal_bindings = {
            "М1": None, "М2": None, "М4": None, "М6": None,
            "М8": None, "М10": None
        }
        self.shunting_signal_colors = {
            "М1": "blue", "М2": "blue", "М4": "blue", 
            "М6": "blue", "М8": "blue", "М10": "blue"
        }
        
        self.route_system = RouteSystem(self)
        self.full_route_system = FullRouteSystem(self)
        self.route_integration = RouteIntegration(None)
        
        self.full_route_editor_mode = False
        self.fr_selected_paths = []
        self.fr_selected_section = None
        self.fr_selected_arrow = None
        self.fr_selected_element = None
        self.fr_selected_button = None
        self.fr_selected_position = None
        self.fr_arrows_list = []
        
        self._last_button_coords = None
        self._pending_maneuver_states = {}
        self._active_routes = {}
        self._saved_colors = {}  # Для сохранения цветов при подсветке
        
        # Инициализация менеджера блокировок
        self.lock_manager = RouteLockManager(self)
        
        self.create_engineer_login_button()
        self.create_connection_panel()
        self.create_bottom_panel()
        
        # Создаём оверлей блокировки
        self.create_lock_overlay()
        
        self.toolbar_frame = None
        self.frame = None
        self.canvas_frame = None
        self.scrollbar = None
        
        self.setup_bindings()
        
        self.root.after(200, self.auto_bind_signals)

    def _load_saved_state_on_start(self):

        print("[UI] Предзагрузка сохранённого состояния в память...")
        snapshot = self.state_manager._load_from_file()
        if snapshot:
            self.state_manager.snapshot = snapshot
            self.state_manager._has_saved_state = True
            print(f"[UI] Снапшот загружен в память (timestamp={snapshot.get('timestamp', '?')}). "
                  f"Восстановление будет выполнено при подключении к серверу.")
        else:
            print("[UI] Нет сохранённого снапшота")

    def create_lock_overlay(self):
        
        if self._lock_overlay:
            return
            
        # Создаём оверлей на панели
        self._lock_overlay = tk.Frame(
            self.bottom_panel,
            bg="#000000",
            bd=0,
            highlightthickness=0
        )
        # Изначально скрыт (пока не заблокировано)
        self._lock_overlay.place_forget()
        
        # Добавляем текст "НЕТ ПОДКЛЮЧЕНИЯ"
        lock_label = tk.Label(
            self._lock_overlay,
            text="⚠️ НЕТ ПОДКЛЮЧЕНИЯ К СЕРВЕРУ",
            font=("Times New Roman", 24, "bold"),
            fg="#FF4444",
            bg="#000000"
        )
        lock_label.place(relx=0.5, rely=0.4, anchor="center")
        
        # Добавляем подсказку
        hint_label = tk.Label(
            self._lock_overlay,
            text="Подключитесь к серверу для управления",
            font=("Times New Roman", 14),
            fg="#888888",
            bg="#000000"
        )
        hint_label.place(relx=0.5, rely=0.55, anchor="center")

    def lock_ui(self):
        """Блокирует всю операторскую панель"""
        self.ui_locked = True
        
        # Показываем оверлей
        if self._lock_overlay:
            self._lock_overlay.place(
                x=0, y=0,
                relwidth=1, relheight=1
            )
            self._lock_overlay.lift()
            
        # Блокируем все кнопки визуально
        self._set_all_buttons_state("disabled")
        
        # Обновляем статус
        self.show_notification("Панель заблокирована — нет подключения к серверу", "warning")
        print("[UI] 🔒 Панель оператора ЗАБЛОКИРОВАНА")

    def unlock_ui(self):
       
        self.ui_locked = False
        
        # Скрываем оверлей
        if self._lock_overlay:
            self._lock_overlay.place_forget()
            
        # Разблокируем все кнопки
        self._set_all_buttons_state("normal")
        
        print("[UI] 🔓 Панель оператора РАЗБЛОКИРОВАНА")

    def _set_all_buttons_state(self, state):
        
        # Кнопки маршрутов
        for btn in self.route_buttons.values():
            if hasattr(btn, 'itemconfig') and hasattr(btn, 'oval'):
                if state == "disabled":
                    btn.itemconfig(btn.oval, fill="#333333", outline="#555555")
                else:
                    btn.itemconfig(btn.oval, fill=btn.original_fill, outline=btn.original_outline)
        
        # Кнопки стрелок (большие)
        for btn in self.top_arrows_big.values():
            if hasattr(btn, 'itemconfig') and hasattr(btn, 'oval'):
                if state == "disabled":
                    btn.itemconfig(btn.oval, fill="#333333", outline="#555555")
                else:
                    btn.itemconfig(btn.oval, fill=btn.original_fill, outline=btn.original_outline)
        
        # Кнопки поездных сигналов
        for btn in self.train_buttons.values():
            if hasattr(btn, 'itemconfig') and hasattr(btn, 'oval'):
                if state == "disabled":
                    btn.itemconfig(btn.oval, fill="#333333", outline="#555555")
                else:
                    btn.itemconfig(btn.oval, fill=btn.original_fill, outline=btn.original_outline)
        
        # Кнопки маневровых сигналов
        for btn in self.shunting_buttons.values():
            if hasattr(btn, 'itemconfig') and hasattr(btn, 'oval'):
                if state == "disabled":
                    btn.itemconfig(btn.oval, fill="#333333", outline="#555555")
                else:
                    btn.itemconfig(btn.oval, fill=btn.original_fill, outline=btn.original_outline)
        
        # Кнопки пригласительных
        for btn in self.invite_buttons.values():
            if hasattr(btn, 'itemconfig') and hasattr(btn, 'oval'):
                if state == "disabled":
                    btn.itemconfig(btn.oval, fill="#333333", outline="#555555")
                else:
                    btn.itemconfig(btn.oval, fill=btn.original_fill, outline=btn.original_outline)
        
        # Кнопки в нижней панели (1ВК, 2ВК, 4ВК, 6ВК)
        for btn in self.bottom_arrows.values():
            if hasattr(btn, 'itemconfig') and hasattr(btn, 'oval'):
                if state == "disabled":
                    btn.itemconfig(btn.oval, fill="#333333", outline="#555555")
                else:
                    btn.itemconfig(btn.oval, fill=btn.original_fill, outline=btn.original_outline)

    def auto_bind_signals(self):
        from config import elements
        
        print("[UI] Автоматическая привязка сигналов...")
        
        for schema_name in ["Н", "Ч1", "Ч2"]:
            for elem in elements:
                if hasattr(elem, 'name') and elem.name == schema_name:
                    if isinstance(elem, (DoubleSignal, DoubleSignalMirrored)):
                        button_name = schema_name
                        self.train_signal_bindings[button_name] = elem
                        # Привязываем правую кнопку для контекстного меню
                        for item_id in elem.line_ids:
                            elem.canvas.tag_bind(
                                item_id, "<ButtonPress-3>",
                                lambda e, sn=button_name: self.show_signal_context_menu(e, sn)
                            )
                        print(f"[UI] Автопривязка поездного {button_name} с контекстным меню")
                        break
        
        for schema_name in ["М1", "М2", "М4", "М6", "М8", "М10"]:
            for elem in elements:
                if hasattr(elem, 'name') and elem.name == schema_name:
                    if isinstance(elem, (SingleSignal, SingleSignalMirrored)):
                        button_name = schema_name
                        self.shunting_signal_bindings[button_name] = elem
                        # Привязываем правую кнопку для контекстного меню
                        for item_id in elem.line_ids:
                            elem.canvas.tag_bind(
                                item_id, "<ButtonPress-3>",
                                lambda e, sn=button_name: self.show_signal_context_menu(e, sn)
                            )
                        print(f"[UI] Автопривязка маневрового {button_name} с контекстным меню")
                        break
        
        for button_name in ["Н", "Ч1", "Ч2"]:
            signal = self.train_signal_bindings.get(button_name)
            if signal:
                self.invite_signal_bindings[button_name] = signal
                print(f"[UI] Автопривязка пригласительного {button_name}")
        
        print("[UI] Автоматическая привязка сигналов завершена")

    # КОНТЕКСТНОЕ МЕНЮ ДЛЯ СВЕТОФОРОВ 
    
    def show_signal_context_menu(self, event, signal_name: str):

        if not self.check_connection():
            return
        
        is_train = signal_name in ["Н", "Ч1", "Ч2"]
        is_shunting = signal_name in ["М1", "М2", "М4", "М6", "М8", "М10"]
        
        if not is_train and not is_shunting:
            return
        
        routes = self.get_available_routes_for_signal(signal_name)
        
        menu = tk.Menu(self.root, tearoff=0, bg="#333333", fg="white",
                       activebackground="#555555", activeforeground="white")
        
        # КНОПКА СБРОСА МАРШРУТА 
        button = self.get_button_for_signal(signal_name)
        if self.full_route_system.is_active_for_button(button):
            menu.add_command(
                label="Отменить маршрут",
                command=lambda: self.reset_route_from_signal(signal_name),
                font=("Times New Roman", 12),
                foreground="#FFD700"
            )
            menu.add_separator()
        
        # Проверяем активный маршрут для этого сигнала
        active_routes = self.full_route_system.get_all_active_routes()
        active_for_signal = [r for r in active_routes if r.end_button == button]
        
        if active_for_signal:
            menu.add_command(
                label="Отменить маршрут (активный)",
                command=lambda: self.reset_route_from_signal(signal_name),
                font=("Times New Roman", 12),
                foreground="#FF6666"
            )
            menu.add_separator()
        
        for route_info in routes:
            end_signal = route_info.get("end_signal", "")
            display_text = f"{signal_name} → {end_signal}"
            
            menu.add_command(
                label=display_text,
                command=lambda end=end_signal, rid=route_info.get("route_id", ""): 
                    self.activate_route_from_signal(signal_name, rid, end),
                font=("Times New Roman", 12)
            )
        
        if not routes and not active_for_signal:
            menu.add_command(label="Нет доступных маршрутов", state="disabled")
        
        try:
            menu.post(event.x_root, event.y_root)
        except Exception as e:
            print(f"[UI] Ошибка показа меню: {e}")

    def reset_route_from_signal(self, signal_name: str):

        if not self.check_connection():
            return
        
        button = self.get_button_for_signal(signal_name)
        
        # Проверяем, есть ли активный маршрут для этой кнопки
        if not self.full_route_system.is_active_for_button(button):
            self.show_notification(f"Нет активного маршрута от {signal_name}", "warning")
            return
        
        # НЕМЕДЛЕННО: сбрасываем сигналы в красный
        self._reset_train_signals_to_red()
        
        # Записываем в лог отмену маршрута
        from logger import logger
        from datetime import datetime
        ts = datetime.now().strftime("%H:%M:%S")
        log_text = f"[{ts}] Отмена маршрута от сигнала {signal_name}"
        logger.log(log_text)
        if self.ws_client:
            self.ws_client.send_command("set_route", route=f"LOG_INFO_Отмена маршрута от {signal_name}")
        
        self.show_notification(f"Маршрут от {signal_name} отменён", "info")
        
        # Отправляем команду release_route на сервер
        if hasattr(self, '_active_routes'):
            for route_name in list(self._active_routes.keys()):
                if not route_name.startswith("LOG_"):
                    server_route_name = self.get_server_route_name_from_route(route_name)
                    if server_route_name:
                        self.send_command_to_server("release_route", route=server_route_name)
        
        # ЧЕРЕЗ 3 СЕК: снимаем подсветку маршрута 
        def delayed_deactivate():
            self.full_route_system.deactivate(button)
            self.lock_manager.deactivate_current()
            self.update_route_buttons_state()
            from logger import logger
            from datetime import datetime
            ts2 = datetime.now().strftime("%H:%M:%S")
            logger.log(f"[{ts2}] Подсветка маршрута снята")
        
        self.root.after(3000, delayed_deactivate)

    def _reset_train_signals_to_red(self):
        
        for signal_name, signal in self.train_signal_bindings.items():
            if signal:
                self.set_signal_color(signal, "red", force=True)
                self.train_signal_colors[signal_name] = "red"
        # Маневровые — сбрасываем в синий (закрыт)
        for signal_name, signal in self.shunting_signal_bindings.items():
            if signal:
                self.set_signal_color(signal, "blue", force=True)
                self.shunting_signal_colors[signal_name] = "blue"

    def update_route_buttons_state(self):
       
        for button_name in ["1", "2", "4", "6", "НАП", "2 - 4"]:
            if button_name in self.route_buttons:
                btn = self.route_buttons[button_name]
                if hasattr(btn, 'oval'):
                    btn.itemconfig(btn.oval, fill=btn.original_fill)

    def get_available_routes_for_signal(self, signal_name: str) -> List[Dict]:

        routes = []
        
        # Определяем тип сигнала
        is_train = signal_name in ["Н", "Ч1", "Ч2"]
        is_shunting = signal_name in ["М1", "М2", "М4", "М6", "М8", "М10"]
        
        if is_train:
            if signal_name == "Н":
                routes.append({"route_id": "FR_1_1", "end_signal": "Ч1"})
                routes.append({"route_id": "FR_1_0", "end_signal": "Ч2"})
        
        elif is_shunting:
            # НОВОЕ: Маршруты для всех маневровых сигналов 
            
            # М2 - начальный сигнал для маршрутов через 2-4СП и 6СП
            if signal_name == "М2":
                routes.append({"route_id": "FR_2-4_3", "end_signal": "М4"})
                routes.append({"route_id": "FR_2-4_2", "end_signal": "М6"})
                routes.append({"route_id": "FR_6_5", "end_signal": "М8"})
                routes.append({"route_id": "FR_6_6", "end_signal": "М10"})
            
            # М6 - маршрут обратно к М2
            elif signal_name == "М6":
                routes.append({"route_id": "FR_M6_M2", "end_signal": "М2"})
            
            # М4 - маршрут к М2 (через 2-4СП)
            elif signal_name == "М4":
                routes.append({"route_id": "FR_M4_M2", "end_signal": "М2"})
            
            # М8 - маршрут к М2 (через 6СП)
            elif signal_name == "М8":
                routes.append({"route_id": "FR_M8_M2", "end_signal": "М2"})
            
            # М10 - маршрут к М2 (через 6СП)
            elif signal_name == "М10":
                routes.append({"route_id": "FR_M10_M2", "end_signal": "М2"})
            
            # М1 - только на Н (поездной)
            elif signal_name == "М1":
                routes.append({"route_id": "FR_M1_N", "end_signal": "Н"})
        
        return routes

    def get_button_for_signal(self, signal_name: str) -> str:
        """Возвращает кнопку для сигнала"""
        button_map = {
            "Н": "1",
            "Ч1": "1",
            "Ч2": "1",
            "М2": "2-4",
            "М4": "2-4",
            "М6": "2-4",
            "М8": "6",
            "М10": "6",
            "М1": "1"
        }
        return button_map.get(signal_name, "1")

    def activate_route_from_signal(self, signal_name: str, route_id: str, end_signal: str):

        if not self.check_connection():
            return
        
        # Проверяем через менеджер блокировок
        can_activate, reason = self.lock_manager.can_activate_route(route_id)
        if not can_activate:
            self.show_notification(f"{reason}", "error")
            return
        
        # Проверяем, не активен ли уже этот маршрут
        active_routes = self.full_route_system.get_all_active_routes()
        for route in active_routes:
            if route.route_id == route_id:
                self.show_notification(f"Маршрут {signal_name} → {end_signal} уже активен", "warning")
                return
        
        button = self.get_button_for_signal(signal_name)
        
        # Находим маршрут
        route_to_activate = None
        for route in self.full_route_system.routes:
            if route.route_id.startswith(route_id):
                route_to_activate = route
                break
        
        if not route_to_activate:
            # Не показываем уведомление "маршрут не найден"
            return
        
        success = self.full_route_system.activate(button, route_id=route_id, color="#FFD700")
        
        if success:
            # Регистрируем блокировку
            self.lock_manager.activate_route(route_to_activate, route_id)
            self.show_notification(f"Маршрут {signal_name} → {end_signal} активирован", "success")
            
            # Отправляем команду на сервер
            server_route_name = self.get_server_route_name(route_id)
            if server_route_name:
                self.send_command_to_server("set_route", route=server_route_name)
        else:
            self.show_notification(f"Не удалось активировать маршрут {signal_name} → {end_signal}", "error")

    def deactivate_route_from_signal(self, signal_name: str):

        if not self.check_connection():
            return
        
        button = self.get_button_for_signal(signal_name)
        
        # Находим активный маршрут для этого сигнала
        active_routes = self.full_route_system.get_all_active_routes()
        route_to_deactivate = None
        
        for route in active_routes:
            if route.end_button == button:
                route_to_deactivate = route
                break
        
        if not route_to_deactivate:
            self.show_notification(f"Нет активного маршрута от {signal_name}", "warning")
            return
        
        # НЕМЕДЛЕННО: сбрасываем сигналы в красный 
        self._reset_train_signals_to_red()
        
        # Записываем в лог
        from logger import logger
        from datetime import datetime
        ts = datetime.now().strftime("%H:%M:%S")
        logger.log(f"[{ts}] Отмена маршрута от сигнала {signal_name}")
        if self.ws_client:
            self.ws_client.send_command("set_route", route=f"LOG_INFO_Отмена маршрута от {signal_name}")
        
        self.show_notification(f"Маршрут {signal_name} снят", "info")
        
        # Отправляем команду на сервер
        server_route_name = self.get_server_route_name(route_to_deactivate.route_id)
        if server_route_name:
            self.send_command_to_server("release_route", route=server_route_name)
        
        # ЧЕРЕЗ 3 СЕК: снимаем подсветку маршрута 
        end_button = route_to_deactivate.end_button
        def delayed_deactivate():
            self.full_route_system.deactivate(end_button)
            self.lock_manager.deactivate_current()
            from logger import logger
            from datetime import datetime
            ts2 = datetime.now().strftime("%H:%M:%S")
            logger.log(f"[{ts2}] Подсветка маршрута снята")
        
        self.root.after(3000, delayed_deactivate)

    def get_server_route_name(self, route_id: str) -> str:

        server_routes = {
            "FR_1_0": "N_T1_lower",
            "FR_1_1": "N_T1_upper",
            "FR_2-4_2": "T1_T2",
            "FR_2-4_3": "M2_M4",
            "FR_6_5": "T1_T3",
            "FR_6_6": "T1_depot",
        }
        
        # Ищем по префиксу
        for prefix, server_name in server_routes.items():
            if route_id.startswith(prefix):
                return server_name
        
        return None

    def get_server_route_name_from_route(self, route_name: str) -> str:

        server_routes = {
            "N_CH1": "N_T1_upper",
            "N_CH2": "N_T1_lower",
            "M2_M4": "M2_M4",
            "M2_M6": "T1_T2",
            "M2_M8": "T1_T3",
            "M2_M10": "T1_depot",
            "M6_M2": "M6_M2",
        }
        return server_routes.get(route_name)

    # КОНЕЦ БЛОКА КОНТЕКСТНОГО МЕНЮ

    def check_connection(self) -> bool:
      
        if self.ui_locked:
            self.show_notification("Панель заблокирована! Подключитесь к серверу.", "error")
            return False
        
        if not self.connection_status:
            self.show_notification("Подключитесь к серверу для выполнения команды", "error")
            return False
        return True

    def create_connection_panel(self):
        connection_frame = tk.Frame(self.root, bg="#2b2b2b", height=35)
        connection_frame.pack(side="top", fill="x")
        connection_frame.pack_propagate(False)
        
        self.led_indicator = tk.Canvas(connection_frame, width=12, height=12, bg="#2b2b2b", highlightthickness=0)
        self.led_indicator.pack(side="left", padx=(10, 5), pady=10)
        self.led_oval = self.led_indicator.create_oval(2, 2, 10, 10, fill="#555", outline="#333")
        
        self.status_label = tk.Label(
            connection_frame, text="Отключено",
            bg="#2b2b2b", fg="#888",
            font=("Times New Roman", 10)
        )
        self.status_label.pack(side="left", padx=5)
        
        tk.Label(
            connection_frame, text="URL:",
            bg="#2b2b2b", fg="#ccc",
            font=("Times New Roman", 10)
        ).pack(side="left", padx=(20, 5))
        
        self.url_entry = tk.Entry(
            connection_frame, width=30,
            bg="#444", fg="white",
            insertbackground="white",
            relief="flat"
        )
        self.url_entry.pack(side="left", padx=5)
        self.url_entry.insert(0, "ws://localhost:8765")
        
        self.connect_btn = tk.Button(
            connection_frame, text="Подключиться",
            command=self.toggle_connection,
            bg="#444", fg="white",
            font=("Times New Roman", 10),
            padx=10, pady=2
        )
        self.connect_btn.pack(side="left", padx=10)
        
        tk.Frame(connection_frame, width=2, bg="#555").pack(side="left", fill="y", padx=10)
        
        self.sync_btn = tk.Button(
            connection_frame, text="Синхр.",
            command=self.sync_with_server,
            bg="#444", fg="white",
            font=("Times New Roman", 10),
            padx=8, pady=2,
            state="disabled"
        )
        self.sync_btn.pack(side="left", padx=5)

    def set_connection_status(self, connected: bool):
        old_status = self.connection_status
        self.connection_status = connected
        
        if connected:
            self.led_indicator.itemconfig(self.led_oval, fill="#00AA00", outline="#00FF00")
            self.status_label.config(text="Подключено", fg="#00AA00")
            self.connect_btn.config(text="Отключиться")
            self.sync_btn.config(state="normal")
            
            # Восстанавливаем состояние при подключении
            self._restore_ui_state()
            
            self.unlock_ui()
        else:
            # Сохраняем состояние перед отключением
            if old_status:
                self.save_current_state()
            
            self.led_indicator.itemconfig(self.led_oval, fill="#555", outline="#333")
            self.status_label.config(text="Отключено", fg="#888")
            self.connect_btn.config(text="Подключиться")
            self.sync_btn.config(state="disabled")
            self.lock_ui()
            
            # Сбрасываем флаг восстановления
            self._state_restored = False

    def toggle_connection(self):
        if self.connection_status:
            if self.ws_client:
                self.ws_client.disconnect()
                self.ws_client = None
        else:
            url = self.url_entry.get().strip()
            self.ws_client = WebSocketClient(self)
            self.ws_client.connect(url)

    def set_ws_client(self, ws_client):
        self.ws_client = ws_client
        self.route_integration.set_ws_client(ws_client)

    def send_command_to_server(self, command: str, **kwargs):
        if self.ws_client and self.connection_status:
            return self.ws_client.send_command(command, **kwargs)
        else:
            self.show_notification("Нет подключения к серверу", "error")
            return False

    def call_method_on_device(self, device: str, method: str):
        if self.ws_client and self.connection_status:
            return self.ws_client.call_method(device, method)
        else:
            self.show_notification(f"Нет подключения. {device}.{method} не выполнена", "error")
            return False

    def show_notification(self, message: str, type: str = "info"):
        # Убираем эмодзи из сообщения
        clean_message = message.replace("❌ ", "").replace("🔒 ", "").replace("🔓 ", "").replace("⚠️ ", "")
        print(f"[{type.upper()}] {clean_message}")
        
        notification = tk.Label(
            self.bottom_panel,
            text=clean_message,
            bg="#444",
            fg="#FFA500" if type == "error" else "#00AA00",
            font=("Times New Roman", 10)
        )
        notification.place(x=10, y=5)
        self.root.after(3000, notification.destroy)

    def sync_with_server(self):
        if self.ws_client and self.connection_status:
            self.send_command_to_server("get_full_state")
            self.show_notification("Запрос синхронизации отправлен", "info")

    def apply_color_from_server(self, obj_name: str, color: str):
        print(f"[COLOR FROM SERVER] {obj_name} -> {color}")
        
        if obj_name in ["1 СП", "2 - 4СП", "6 СП"]:
            for section in sections:
                if section.name == obj_name:
                    self._set_section_color(section, color)
                    return
        
        for elem in elements:
            if hasattr(elem, 'name') and elem.name == obj_name and hasattr(elem, 'arrow_type'):
                self._set_arrow_scheme_color(elem, color)
                return
        
        for elem in elements:
            if hasattr(elem, 'name') and elem.name == obj_name and hasattr(elem, 'current_color'):
                self.set_signal_color_from_server(elem, color)
                return

    def _set_section_color(self, section, color: str):
        section.fill_color = color
        
        for element in section.elements:
            if hasattr(element, 'arrow_type'):
                if element.arrow_type == "minus" and hasattr(element, 'diagonal_fill_ids'):
                    for fill_id in element.diagonal_fill_ids:
                        try:
                            element.canvas.itemconfig(fill_id, fill=color)
                        except:
                            pass
                elif element.arrow_type == "plus" and hasattr(element, 'horizontal_fill_ids'):
                    for fill_id in element.horizontal_fill_ids:
                        try:
                            element.canvas.itemconfig(fill_id, fill=color)
                        except:
                            pass
            elif hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                try:
                    element.canvas.itemconfig(element.line_ids[1], fill=color)
                except:
                    pass

    def _set_arrow_scheme_color(self, arrow, color: str):
        if not arrow:
            return
        
        if hasattr(arrow, 'arrow_type'):
            if arrow.arrow_type == "minus" and hasattr(arrow, 'diagonal_fill_ids'):
                for fill_id in arrow.diagonal_fill_ids:
                    try:
                        arrow.canvas.itemconfig(fill_id, fill=color)
                    except:
                        pass
            elif arrow.arrow_type == "plus" and hasattr(arrow, 'horizontal_fill_ids'):
                for fill_id in arrow.horizontal_fill_ids:
                    try:
                        arrow.canvas.itemconfig(fill_id, fill=color)
                    except:
                        pass
        elif hasattr(arrow, 'line_ids') and len(arrow.line_ids) >= 2:
            try:
                arrow.canvas.itemconfig(arrow.line_ids[1], fill=color)
            except:
                pass

    # Описание элементов каждого маршрута для умного снятия подсветки
    ROUTE_ELEMENTS = {
        "N_CH1":  {"signals": ["Н", "Ч1"], "paths": ["NAP"], "arrows": ["1"], "shunting_black": ["М1"], "shunting_blue": ["М6", "М4"]},
        "N_M6":   {"signals": ["Н", "Ч1"], "paths": ["NAP"], "arrows": ["1"], "shunting_black": ["М1"], "shunting_blue": ["М6", "М4"]},
        "N_CH2":  {"signals": ["Н", "Ч2"], "paths": ["NAP", "SAP"], "arrows": ["1"], "shunting_black": [], "shunting_blue": ["М1", "М4", "М6"]},
        "N_M4":   {"signals": ["Н", "Ч2"], "paths": ["NAP", "SAP"], "arrows": ["1"], "shunting_black": [], "shunting_blue": ["М1", "М4", "М6"]},
        "M2_M4":  {"signals": ["М2", "М4"], "paths": ["TS1"], "arrows": ["2", "4"], "shunting_black": [], "shunting_blue": []},
        "M2_M6":  {"signals": ["М2", "М6"], "paths": [],      "arrows": ["2", "4"], "shunting_black": [], "shunting_blue": []},
        "M2_M8":  {"signals": ["М2", "М8"], "paths": ["TS2"], "arrows": ["2", "6"], "shunting_black": [], "shunting_blue": []},
        "M2_M10": {"signals": ["М2", "М10"],"paths": ["TS2", "TS3"], "arrows": ["2", "6"], "shunting_black": [], "shunting_blue": []},
        "M6_M2":  {"signals": ["М6", "М2"], "paths": ["TS1"], "arrows": ["4", "2"], "shunting_black": [], "shunting_blue": []},
    }

    def highlight_route_by_name(self, route_name: str, color: str = "#FFD700"):
        # Пропускаем логи
        if route_name.startswith("LOG_"):
            print(f"[UI] Пропускаем лог-маршрут {route_name}")
            return
        
        print(f"[UI] Подсветка маршрута {route_name} цветом {color}")
        info = self.ROUTE_ELEMENTS.get(route_name)
        if not info:
            print(f"[UI] НЕИЗВЕСТНЫЙ МАРШРУТ: {route_name}")
            return

        # Запоминаем маршрут как активный
        self._active_routes[route_name] = info

        for sig in info["signals"]:
            self._highlight_signal(sig, color)
        for path in info["paths"]:
            self._highlight_path(path, color)
        for arrow in info["arrows"]:
            self._highlight_arrow(arrow, color)
        for sig in info.get("shunting_black", []):
            self._set_shunting_signal_color(sig, "black")
        for sig in info.get("shunting_blue", []):
            self._set_shunting_signal_color(sig, "blue")

    def clear_route_highlight_by_name(self, route_name: str):
        print(f"[UI] Снятие подсветки маршрута {route_name}")
        info = self.ROUTE_ELEMENTS.get(route_name)
        if not info:
            return

        # Убираем из активных
        self._active_routes.pop(route_name, None)

        # Собираем элементы, которые ещё используются другими активными маршрутами
        used_signals = set()
        used_paths   = set()
        used_arrows  = set()
        for other_name, other_info in self._active_routes.items():
            used_signals.update(other_info.get("signals", []))
            used_paths.update(other_info.get("paths", []))
            used_arrows.update(other_info.get("arrows", []))

        # Снимаем подсветку только с тех, кто больше не нужен
        for sig in info["signals"]:
            if sig not in used_signals:
                self._unhighlight_signal(sig)
                if sig in ("Н", "Ч1", "Ч2"):
                    self._set_train_signal_default(sig)
        for path in info["paths"]:
            if path not in used_paths:
                self._unhighlight_path(path)
        for arrow in info["arrows"]:
            if arrow not in used_arrows:
                self._unhighlight_arrow(arrow)

        # Маневровые сигналы возвращаем в дефолтный синий
        # (только если они не заняты другим маршрутом)
        all_shunting_black = set()
        for other_info in self._active_routes.values():
            all_shunting_black.update(other_info.get("shunting_black", []))

        for sig in info.get("shunting_black", []):
            if sig not in all_shunting_black:
                self._set_shunting_signal_color(sig, "blue")
        for sig in info.get("shunting_blue", []):
            if sig not in used_signals:
                self._set_shunting_signal_color(sig, "blue")

    def _set_train_signal_default(self, signal_name):
        signal = self.train_signal_bindings.get(signal_name)
        if signal:
            self.set_signal_color(signal, "red", force=True)
            self.train_signal_colors[signal_name] = "red"
            print(f"[UI] Поездной {signal_name} -> КРАСНЫЙ")

    def _set_shunting_signal_color(self, button_name, color):
        signal = self.shunting_signal_bindings.get(button_name)
        if not signal:
            return
        
        self.shunting_signal_colors[button_name] = color
        
        if hasattr(signal, 'lamps'):
            for lamp in signal.lamps:
                try:
                    signal.canvas.itemconfig(lamp, fill=color)
                except:
                    pass
        elif hasattr(signal, 'lamp'):
            try:
                signal.canvas.itemconfig(signal.lamp, fill=color)
            except:
                pass
        
        print(f"[UI] Маневровый {button_name} установлен цвет: {color}")

    def _get_current_arrow_element(self, arrow_info):
        
        # Если arrow_info — строка (имя стрелки типа "1", "2", "4", "6")
        if isinstance(arrow_info, str):
            # Сначала ищем через arrow_bindings
            bound = self.arrow_bindings.get(arrow_info)
            if bound is not None:
                # Проверяем, что объект ещё существует в elements
                if bound in elements:
                    return bound
                else:
                    # Обновляем привязку — ищем по имени
                    for elem in elements:
                        if hasattr(elem, 'name') and elem.name == arrow_info and hasattr(elem, 'arrow_type'):
                            self.arrow_bindings[arrow_info] = elem
                            return elem
            # Если не нашли через arrow_bindings, ищем по имени
            for elem in elements:
                if hasattr(elem, 'name') and elem.name == arrow_info and hasattr(elem, 'arrow_type'):
                    return elem
            return None
        
        # Если arrow_info — словарь
        if not isinstance(arrow_info, dict):
            return None
        
        # Сначала проверяем кэшированный элемент
        element = arrow_info.get("element")
        if element is not None:
            return element
        
        # Ищем по имени через arrow_bindings
        arrow_number = arrow_info.get("arrow_number", arrow_info.get("element_name", ""))
        if arrow_number:
            bound = self.arrow_bindings.get(arrow_number)
            if bound is not None:
                # Проверяем, что объект ещё существует
                if bound in elements:
                    return bound
                else:
                    # Обновляем привязку
                    for elem in elements:
                        if hasattr(elem, 'name') and elem.name == arrow_number and hasattr(elem, 'arrow_type'):
                            self.arrow_bindings[arrow_number] = elem
                            return elem
        
        # Ищем по имени среди всех элементов
        if arrow_number:
            section = arrow_info.get("section")
            if section:
                for elem in getattr(section, 'elements', []):
                    if hasattr(elem, 'name') and elem.name == arrow_number and hasattr(elem, 'arrow_type'):
                        return elem
            for elem in elements:
                if hasattr(elem, 'name') and elem.name == arrow_number and hasattr(elem, 'arrow_type'):
                    return elem
        return None

    def _normalize_arrow_info(self, arrow_info):
    
        if isinstance(arrow_info, str):
            # Получаем текущее состояние стрелки чтобы определить position
            state = self.arrow_states.get(arrow_info, {}).get("state", "plus")
            return {
                "arrow_number": arrow_info,
                "arrow_position": state if state in ("plus", "minus") else "plus",
                "element_type": "arrow",
                "element_name": arrow_info,
                "element": None,
                "section": None,
            }
        return arrow_info

    def _highlight_arrow(self, arrow_info, color, canvas=None):
        if not color:
            return
        # Нормализуем: строка → словарь
        arrow_info = self._normalize_arrow_info(arrow_info)
        element = self._get_current_arrow_element(arrow_info)
        if element is None:
            print(f"[_highlight_arrow] Элемент не найден: {arrow_info}")
            return
        
        position = arrow_info.get("arrow_position")
        element_type = arrow_info.get("element_type", "arrow")
        element_name = arrow_info.get("arrow_number", arrow_info.get("element_name", ""))
        
        c = canvas or getattr(element, 'canvas', None)
        if not c:
            return
        
        # Используем ID элемента как ключ для сохранения цветов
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

    def _unhighlight_arrow(self, arrow_info, canvas=None):
        # Нормализуем: строка → словарь
        arrow_info = self._normalize_arrow_info(arrow_info)
        element = self._get_current_arrow_element(arrow_info)
        if element is None:
            return
        
        element_name = arrow_info.get("arrow_number", arrow_info.get("element_name", ""))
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
        
        # Удаляем сохранённые цвета для этого элемента
        if elem_id in self._saved_colors:
            del self._saved_colors[elem_id]

    def _highlight_signal(self, button_name, color):
        signal = self.train_signal_bindings.get(button_name)
        if signal:
            if hasattr(signal, 'lamps'):
                for lamp in signal.lamps:
                    try:
                        signal.canvas.itemconfig(lamp, fill=color)
                    except:
                        pass
            elif hasattr(signal, 'lamp'):
                try:
                    signal.canvas.itemconfig(signal.lamp, fill=color)
                except:
                    pass
            return
        
        signal = self.shunting_signal_bindings.get(button_name)
        if signal:
            pass

    def _unhighlight_signal(self, button_name):
        signal = self.train_signal_bindings.get(button_name)
        if signal:
            color = self.train_signal_colors.get(button_name, "red")
            if hasattr(signal, 'lamps'):
                for lamp in signal.lamps:
                    try:
                        signal.canvas.itemconfig(lamp, fill=color)
                    except:
                        pass
            elif hasattr(signal, 'lamp'):
                try:
                    signal.canvas.itemconfig(signal.lamp, fill=color)
                except:
                    pass
            return
        
        signal = self.shunting_signal_bindings.get(button_name)
        if signal:
            color = self.shunting_signal_colors.get(button_name, "blue")
            if hasattr(signal, 'lamps'):
                for lamp in signal.lamps:
                    try:
                        signal.canvas.itemconfig(lamp, fill=color)
                    except:
                        pass
            elif hasattr(signal, 'lamp'):
                try:
                    signal.canvas.itemconfig(signal.lamp, fill=color)
                except:
                    pass

    def _highlight_path(self, path_name: str, color: str):
        print(f"[UI] Подсветка пути {path_name} цветом {color}")
        for elem in elements:
            if hasattr(elem, 'name') and elem.name == path_name:
                if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                    try:
                        elem.canvas.itemconfig(elem.line_ids[1], fill=color)
                    except:
                        pass
                break

    def _unhighlight_path(self, path_name: str):
        for elem in elements:
            if hasattr(elem, 'name') and elem.name == path_name:
                if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                    try:
                        elem.canvas.itemconfig(elem.line_ids[1], fill="black")
                    except:
                        pass
                break

    def _start_signal_blinking(self, signal, color="white"):
        if not signal:
            return
        
        self._stop_signal_blinking(signal)
        
        if not hasattr(signal, '_blink_state'):
            signal._blink_state = {"active": False, "id": None, "visible": True}
        
        signal._blink_state["active"] = True
        signal._blink_state["visible"] = True
        
        def blink():
            if not hasattr(signal, '_blink_state') or not signal._blink_state.get("active", False):
                return
            
            if not signal or signal not in elements:
                return
            
            current_color = color if signal._blink_state.get("visible", False) else "black"
            signal._blink_state["visible"] = not signal._blink_state.get("visible", False)
            
            if hasattr(signal, 'lamps'):
                for lamp in signal.lamps:
                    try:
                        signal.canvas.itemconfig(lamp, fill=current_color)
                    except:
                        pass
            elif hasattr(signal, 'lamp'):
                try:
                    signal.canvas.itemconfig(signal.lamp, fill=current_color)
                except:
                    pass
            
            if signal._blink_state.get("active", False):
                signal._blink_state["id"] = self.root.after(500, blink)
        
        blink()

    def _stop_signal_blinking(self, signal):
        if not signal:
            return
        
        if hasattr(signal, '_blink_state') and signal._blink_state.get("id"):
            try:
                self.root.after_cancel(signal._blink_state["id"])
            except:
                pass
            signal._blink_state["id"] = None
            signal._blink_state["active"] = False

    def set_signal_color(self, signal, color, force=False):
        if not signal or signal not in elements:
            return
        
        if not force and not self.connection_status:
            print(f"[UI] НЕТ ПОДКЛЮЧЕНИЯ К СЕРВЕРУ! Цвет сигнала НЕ изменён")
            return
        
        # Если это поездной сигнал (DoubleSignal), запрещаем установку синего цвета
        if isinstance(signal, (DoubleSignal, DoubleSignalMirrored)):
            # Разрешаем: красный, зелёный, чёрный (конечный сигнал), белый
            if color not in ["red", "green", "black", "white", "white_blink"]:
                print(f"[UI] ЗАПРЕЩЕН цвет '{color}' для поездного сигнала {signal.name if signal.name else 'без имени'}, оставляем красный")
                # Если передан синий или жёлтый - игнорируем
                if color in ["blue", "yellow", "#FFD700"]:
                    return
                color = "red"
        
        if isinstance(signal, (SingleSignal, SingleSignalMirrored)):
            if color not in ["white", "white_blink", "blue", "black", "#FFD700"]:
                print(f"[UI] Неизвестный цвет для маневрового: {color}, устанавливаем blue")
                color = "blue"
        
        if color == "white_blink":
            self._start_signal_blinking(signal, "white")
            return
        
        self._stop_signal_blinking(signal)
        
        signal.current_color = color
        
        if hasattr(signal, 'colors') and color in signal.colors:
            signal.current_color_index = signal.colors.index(color)
        
        if hasattr(signal, 'lamps'):
            if isinstance(signal, (DoubleSignal, DoubleSignalMirrored)):
                # Поездной сигнал: lamp2[1] (ближний к палочке) — основной цвет
                # lamp1[0] (дальний от палочки) — всегда чёрный (кроме пригласительного)
                if len(signal.lamps) >= 2:
                    try:
                        signal.canvas.itemconfig(signal.lamps[1], fill=color)
                    except:
                        pass
                if len(signal.lamps) >= 1:
                    try:
                        signal.canvas.itemconfig(signal.lamps[0], fill="black")
                    except:
                        pass
            else:
                for lamp in signal.lamps:
                    try:
                        signal.canvas.itemconfig(lamp, fill=color)
                    except:
                        pass
        elif hasattr(signal, 'lamp'):
            try:
                signal.canvas.itemconfig(signal.lamp, fill=color)
            except:
                pass
        
        print(f"[UI] Установлен цвет сигнала: {color} (force={force}, connected={self.connection_status})")

    def set_signal_color_from_server(self, signal, color):
        self.set_signal_color(signal, color, force=True)

    def _get_maneuver_color_from_state(self, server_name: str) -> str:
        state = {}
        
        if hasattr(self, '_pending_maneuver_states'):
            if server_name in self._pending_maneuver_states:
                state = self._pending_maneuver_states[server_name]
        
        is_closed = (
            not state.get("IsShuntingActive", False) and
            not state.get("IsCallOnActive", False) and
            not state.get("WhiteActive", False) and
            not state.get("BlueActive", False) and
            not state.get("IsOpen", True)
        )
        
        if state.get("IsShuntingActive", False) or state.get("WhiteActive", False):
            return "white"
        elif state.get("IsCallOnActive", False) or state.get("BlueActive", False):
            return "white_blink"
        elif is_closed:
            return "blue"
        else:
            return "black"

    def sync_device_state(self, device_name: str, attr: str, value):
        print(f"UI GOT: {device_name}.{attr} = {value}")
        
        if not self.connection_status:
            print(f"[UI] НЕТ ПОДКЛЮЧЕНИЯ! Обновление от сервера игнорируется")
            return
        
        if device_name in ["1VK", "2VK", "4VK", "6VK"]:
            button_num = device_name[0]
            print(f"[UI] Стрелка {button_num}")
            
            if attr == "SensorPlus" and value:
                if button_num in self.arrow_states:
                    if self.arrow_states[button_num].get("state") == "no_control":
                        print(f"[UI] Выход из 'Нет контроля' по SensorPlus")
                        self.arrow_states[button_num]["_entering_no_control"] = False
                    bound = self.arrow_bindings.get(button_num)
                    if bound:
                        try:
                            stop_animation_for_arrow(bound)
                        except Exception:
                            pass
                    # Принудительно применяем состояние
                    self._apply_arrow_state(button_num, "plus")
                    # Принудительно синхронизируем визуал
                    self._sync_arrow_visual(button_num, "plus")
                    self._enable_arrow_controls(button_num)
                    print(f"[UI] Стрелка {button_num}: ПЛЮС")
                else:
                    print(f"[UI] ОШИБКА: {button_num} нет в arrow_states!")
            
            elif attr == "SensorMinus" and value:
                if button_num in self.arrow_states:
                    if self.arrow_states[button_num].get("state") == "no_control":
                        print(f"[UI] Выход из 'Нет контроля' по SensorMinus")
                        self.arrow_states[button_num]["_entering_no_control"] = False
                    bound = self.arrow_bindings.get(button_num)
                    if bound:
                        try:
                            stop_animation_for_arrow(bound)
                        except Exception:
                            pass
                    # Принудительно применяем состояние
                    self._apply_arrow_state(button_num, "minus")
                    # Принудительно синхронизируем визуал
                    self._sync_arrow_visual(button_num, "minus")
                    self._enable_arrow_controls(button_num)
                    print(f"[UI] Стрелка {button_num}: МИНУС")
                else:
                    print(f"[UI] ОШИБКА: {button_num} нет в arrow_states!")
            
            elif attr == "IsMoving":
                if button_num in self.arrow_states:
                    if value:
                        self._apply_arrow_moving(button_num)
                        print(f"[UI] Стрелка {button_num}: ДВИЖЕТСЯ (IsMoving=True)")
                    else:
                        self._apply_arrow_stopped(button_num)
                        print(f"[UI] Стрелка {button_num}: ОСТАНОВИЛАСЬ (IsMoving=False)")
                else:
                    print(f"[UI] ОШИБКА: {button_num} нет в arrow_states!")
            
            elif attr == "NoControl":
                if button_num in self.arrow_states:
                    if value:
                        self._apply_no_control_state(button_num)
                        print(f"[UI] Стрелка {button_num}: НЕТ КОНТРОЛЯ (NoControl=True)")
                    else:
                        if self.arrow_states[button_num].get("state") == "no_control":
                            print(f"[UI] Выход из 'Нет контроля' по NoControl=False")
                            self.arrow_states[button_num]["_entering_no_control"] = False
                            self._restore_arrow_state_from_sensors(button_num)
                        self._enable_arrow_controls(button_num)
                        print(f"[UI] Стрелка {button_num}: КОНТРОЛЬ ВОССТАНОВЛЕН (NoControl=False)")
                else:
                    print(f"[UI] ОШИБКА: {button_num} нет в arrow_states!")
            
            elif attr == "IsLocked":
                print(f"[UI] Стрелка {button_num}: блокировка={value}")
            
            elif attr == "IsOccupied":
                print(f"[UI] Стрелка {button_num}: занята={value}")
        
        elif device_name in ["N", "CH1", "CH2"]:
            schema_name = self.server_to_schema.get(device_name, device_name)
            button_name = schema_name
            
            if attr == "IsOpen":
                print(f"[UI] Сигнал {button_name}: {'ОТКРЫТ' if value else 'ЗАКРЫТ'}")
            elif attr == "IsStop":
                print(f"[UI] Сигнал {button_name}: запрещает={value}")
            elif attr == "IsRouteSelected":
                print(f"[UI] Сигнал {button_name}: маршрут выбран={value}")
        
        elif device_name in ["M1", "M2", "M4", "M6", "M8", "M10"]:
            schema_name = self.server_to_schema.get(device_name, device_name)
            button_name = schema_name
            
            signal = self.shunting_signal_bindings.get(button_name)
            
            if device_name not in self._pending_maneuver_states:
                self._pending_maneuver_states[device_name] = {}
            self._pending_maneuver_states[device_name][attr] = value
            
            if signal is None:
                from config import elements
                for elem in elements:
                    if hasattr(elem, 'name') and elem.name == schema_name:
                        if isinstance(elem, (SingleSignal, SingleSignalMirrored)):
                            signal = elem
                            self.shunting_signal_bindings[button_name] = signal
                            print(f"[UI] Автоматическая привязка маневрового {button_name}")
                            break
            
            if signal:
                color = self._get_maneuver_color_from_state(device_name)
                self.set_signal_color_from_server(signal, color)
                self.shunting_signal_colors[button_name] = color
                print(f"[UI] Маневровый {button_name}: цвет обновлён на {color} (изменён {attr}={value})")
                print(f"[UI] Текущее состояние: {self._pending_maneuver_states[device_name]}")
            else:
                print(f"[UI] Маневровый {device_name}: {attr}={value} (сигнал не найден на схеме)")
        
        elif device_name in ["T1", "T2", "T3", "SAP", "NAP", "TS1", "TS2", "TS3"]:
            if attr == "IsOccupied":
                print(f"[UI] Путь {device_name}: {'ЗАНЯТ' if value else 'СВОБОДЕН'}")
            elif attr == "IsLocked":
                print(f"[UI] Путь {device_name}: {'ЗАБЛОКИРОВАН' if value else 'СВОБОДЕН'}")
                if value:
                    self._highlight_path(device_name, "#FFD700")
                else:
                    self._unhighlight_path(device_name)
        
        elif device_name == "PLC" and attr == "route":
            route_name = value
            self._active_routes[route_name] = True
            self.highlight_route_by_name(route_name, "#FFD700")

    def _sync_arrow_visual(self, button_num: str, state: str):
        
        print(f"[UI] _sync_arrow_visual: {button_num} -> {state}")
        
        # Проверяем, не идёт ли уже синхронизация
        if hasattr(self, '_syncing_visual') and self._syncing_visual:
            return
        
        # Получаем стрелку из привязки
        arrow = self.arrow_bindings.get(button_num)
        if arrow is None:
            # Пытаемся найти на схеме
            from config import elements
            for elem in elements:
                if hasattr(elem, 'name') and elem.name == button_num and hasattr(elem, 'arrow_type'):
                    arrow = elem
                    self.arrow_bindings[button_num] = arrow
                    break
        
        if arrow is None:
            print(f"[UI] Стрелка {button_num} не найдена для синхронизации")
            return
        
        # Проверяем, не находится ли стрелка в состоянии "Нет контроля"
        if hasattr(arrow, '_no_control_active') and arrow._no_control_active:
            print(f"[UI] Стрелка {button_num} в состоянии 'Нет контроля', пропускаем синхронизацию")
            return
        
        from arrows_plus import (
            ARMUpLineUpLeft, ARMUpLineUpRight, ARMUpLineDownLeft, ARMUpLineDownRight,
            ARMUpLineUpLeftShort, ARMUpLineUpRightShort, ARMUpLineDownLeftShort, ARMUpLineDownRightShort,
            ARMUpLineUpLeftCopy, ARMUpLineUpRightCopy, ARMUpLineDownLeftCopy, ARMUpLineDownRightCopy
        )
        from arrows_minus import (
            ARMLineUpLeft, ARMLineUpRight, ARMLineDownLeft, ARMLineDownRight,
            ARMLineUpLeftNoLine, ARMLineUpRightNoLine, ARMLineDownLeftNoLine, ARMLineDownRightNoLine
        )
        
        class_name = arrow.__class__.__name__
        
        # Определяем направление по имени класса
        direction = None
        if "UpLeft" in class_name:
            direction = "up_left"
        elif "UpRight" in class_name:
            direction = "up_right"
        elif "DownLeft" in class_name:
            direction = "down_left"
        elif "DownRight" in class_name:
            direction = "down_right"
        else:
            # Пытаемся определить по координатам
            if hasattr(arrow, 'x') and hasattr(arrow, 'y'):
                if hasattr(arrow, 'line_ids') and len(arrow.line_ids) >= 2:
                    try:
                        coords = arrow.canvas.coords(arrow.line_ids[1])
                        if coords and len(coords) >= 4:
                            dx = coords[2] - coords[0]
                            dy = coords[3] - coords[1]
                            if abs(dx) > abs(dy):
                                direction = "up_left" if dx < 0 else "up_right"
                            else:
                                direction = "down_left" if dy > 0 else "up_left"
                    except:
                        pass
        
        if direction is None:
            print(f"[UI] Не удалось определить направление стрелки {button_num}")
            return
        
        # Определяем целевой класс
        if state == "plus":
            if direction == "up_left":
                target_class = ARMUpLineUpLeft
            elif direction == "up_right":
                target_class = ARMUpLineUpRight
            elif direction == "down_left":
                target_class = ARMUpLineDownLeft
            elif direction == "down_right":
                target_class = ARMUpLineDownRight
            else:
                return
        else:  # minus
            if direction == "up_left":
                target_class = ARMLineUpLeft
            elif direction == "up_right":
                target_class = ARMLineUpRight
            elif direction == "down_left":
                target_class = ARMLineDownLeft
            elif direction == "down_right":
                target_class = ARMLineDownRight
            else:
                return
        
        # Проверяем, нужно ли менять
        if arrow.__class__ == target_class:
            print(f"[UI] Стрелка {button_num} уже в состоянии {state}")
            return
        
        self._syncing_visual = True
        try:
            print(f"[UI] Трансформация стрелки {button_num}: {arrow.__class__.__name__} -> {target_class.__name__}")
            new_arrow = transform_arrow(arrow, target_class, state)
            if new_arrow:
                # ОБНОВЛЯЕМ arrow_bindings
                self.arrow_bindings[button_num] = new_arrow
                # Сохраняем arrow_type
                if hasattr(arrow, 'arrow_type'):
                    new_arrow.arrow_type = arrow.arrow_type
                # Обновляем ссылки в route_system
                self.route_system.update_arrow_element(button_num, new_arrow)
                self.full_route_system.update_arrow_element(button_num, new_arrow)
                print(f"[UI] Стрелка {button_num} синхронизирована в состояние {state}")
            else:
                print(f"[UI] ОШИБКА: не удалось трансформировать стрелку {button_num}")
        finally:
            self._syncing_visual = False

    def _apply_arrow_state(self, button_num: str, state: str):
        print(f"[UI] _apply_arrow_state: {button_num} -> {state}")
        
        if button_num not in self.arrow_states:
            print(f"[UI] ОШИБКА: {button_num} нет в arrow_states!")
            return
        
        arrow_data = self.arrow_states[button_num]
        
        # Устанавливаем индикаторы
        self.set_indicator_state(button_num, state)
        arrow_data["state"] = state
        self.update_rect_indicator_color(button_num)
        
        # Принудительно синхронизируем визуал
        self._sync_arrow_visual(button_num, state)
        
        # Обновляем состояние в arrow_states
        if state == "plus":
            arrow_data["state"] = "plus"
        elif state == "minus":
            arrow_data["state"] = "minus"
        
        # Обновляем индикаторы ещё раз для надёжности
        self.set_indicator_state(button_num, state)
        self.update_rect_indicator_color(button_num)

    def _apply_no_control_state(self, button_num: str):
        print(f"[UI] _apply_no_control_state: {button_num}")
        
        if button_num not in self.arrow_states:
            return
        
        arrow_data = self.arrow_states[button_num]
        
        if arrow_data.get("state") == "no_control":
            return
        
        current_state = arrow_data.get("state")
        if current_state not in ("no_control", "moving"):
            arrow_data["saved_real_state"] = current_state
        else:
            arrow_data["saved_real_state"] = None
        
        arrow_data["state"] = "no_control"
        arrow_data["_entering_no_control"] = True
        
        self.clear_indicator_state(button_num)
        self.update_rect_indicator_color(button_num)
        self._disable_arrow_controls(button_num, True)
        
        arrow = self.arrow_bindings.get(button_num)
        if arrow:
            self._transform_to_short_version(arrow, button_num, is_no_control=True)
        
        print(f"[UI] Стрелка {button_num}: 'Нет контроля' (Short/Copy версия)")

    def _disable_arrow_controls(self, arrow_number: str, disabled: bool):
        if arrow_number not in self.arrow_states:
            return
        
        self.arrow_states[arrow_number]["controls_disabled"] = disabled
        
        if disabled:
            print(f"[UI] Управление стрелкой {arrow_number} ЗАБЛОКИРОВАНО (NoControl)")
        else:
            print(f"[UI] Управление стрелкой {arrow_number} РАЗБЛОКИРОВАНО")

    def _enable_arrow_controls(self, arrow_number: str):
        if arrow_number not in self.arrow_states:
            return
        
        self.arrow_states[arrow_number]["controls_disabled"] = False
        print(f"[UI] Управление стрелкой {arrow_number} РАЗБЛОКИРОВАНО")

    def _transform_to_short_version(self, arrow, button_num: str, is_no_control: bool = False):
        class_name = arrow.__class__.__name__
        
        short_mapping = {
            "ARMUpLineUpLeft": ARMUpLineUpLeftShort,
            "ARMUpLineUpRight": ARMUpLineUpRightShort,
            "ARMUpLineDownLeft": ARMUpLineDownLeftShort,
            "ARMUpLineDownRight": ARMUpLineDownRightShort,
            "ARMLineUpLeft": ARMUpLineUpLeftShort,
            "ARMLineUpRight": ARMUpLineUpRightShort,
            "ARMLineDownLeft": ARMUpLineDownLeftShort,
            "ARMLineDownRight": ARMUpLineDownRightShort,
        }
        
        target_class = short_mapping.get(class_name)
        if target_class and arrow.__class__ != target_class:
            print(f"[UI] Трансформация в Short: {class_name} -> {target_class.__name__}")
            
            if is_no_control:
                arrow._stop_on_short = True
                arrow._original_state_for_no_control = getattr(arrow, 'arrow_type', None)
            
            new_arrow = transform_arrow(arrow, target_class, "plus")
            if new_arrow:
                self.arrow_bindings[button_num] = new_arrow
                print(f"[UI] Стрелка {button_num} трансформирована в Short версию")
            else:
                print(f"[UI] ОШИБКА: не удалось трансформировать стрелку в Short версию")
        else:
            print(f"[UI] Стрелка {button_num} уже в Short версии или не найдено соответствие")

    def _apply_arrow_moving(self, button_num: str):
        print(f"[UI] _apply_arrow_moving: {button_num}")
        
        if button_num not in self.arrow_states:
            print(f"[UI] ОШИБКА: {button_num} нет в arrow_states!")
            return
        
        arrow_data = self.arrow_states[button_num]
        plus_indicator = arrow_data["plus_indicator"]
        minus_indicator = arrow_data["minus_indicator"]
        
        for indicator in [plus_indicator, minus_indicator]:
            if hasattr(indicator, 'oval'):
                indicator.itemconfig(indicator.oval,
                                    fill=indicator.original_fill,
                                    outline=indicator.original_outline)
        
        arrow_data["state"] = "moving"
        rect_indicator = arrow_data["rect_indicator"]
        if hasattr(rect_indicator, 'rect'):
            rect_indicator.itemconfig(rect_indicator.rect, fill="#8B0000", outline="#FF0000")
            print(f"[UI] Таблетка: ДВИЖЕТСЯ (красный)")
        
        arrow = self.arrow_bindings.get(button_num)
        if arrow:
            self._transform_to_short_version(arrow, button_num)

    def _apply_arrow_stopped(self, button_num: str):
        print(f"[UI] _apply_arrow_stopped: {button_num}")
        
        if button_num not in self.arrow_states:
            print(f"[UI] ОШИБКА: {button_num} нет в arrow_states!")
            return
        
        arrow_data = self.arrow_states[button_num]
        plus_indicator = arrow_data["plus_indicator"]
        minus_indicator = arrow_data["minus_indicator"]
        
        for indicator in [plus_indicator, minus_indicator]:
            if hasattr(indicator, 'oval'):
                if hasattr(indicator, '_orig_fill'):
                    indicator.itemconfig(indicator.oval, fill=indicator._orig_fill)
                if hasattr(indicator, '_orig_outline'):
                    indicator.itemconfig(indicator.oval, outline=indicator._orig_outline)
        
        if arrow_data.get("state") == "moving":
            arrow_data["state"] = None
        if arrow_data.get("state") != "no_control":
            self.update_rect_indicator_color(button_num)
        
        bound_arrow = self.arrow_bindings.get(button_num)
        if bound_arrow:
            try:
                from animation import stop_animation_for_arrow
                stop_animation_for_arrow(bound_arrow)
            except Exception as e:
                print(f"[UI] Ошибка остановки анимации: {e}")

    def _restore_arrow_state_from_sensors(self, button_num: str):
        print(f"[UI] _restore_arrow_state_from_sensors: {button_num}")
        
        if button_num not in self.arrow_states:
            return
        
        arrow_data = self.arrow_states[button_num]
        
        if arrow_data.get("_entering_no_control", False):
            arrow_data["_entering_no_control"] = False
            
            saved_state = arrow_data.get("saved_real_state")
            if saved_state and saved_state not in ("no_control", "moving"):
                print(f"[UI] Восстанавливаем сохранённое состояние: {saved_state}")
                arrow_data["saved_real_state"] = None
                self._apply_arrow_state(button_num, saved_state)
                self._sync_arrow_visual(button_num, saved_state)
                return
            
            arrow = self.arrow_bindings.get(button_num)
            if arrow:
                real_state = self.get_real_arrow_state(arrow)
                if real_state:
                    print(f"[UI] Восстанавливаем состояние по стрелке: {real_state}")
                    self._apply_arrow_state(button_num, real_state)
                    self._sync_arrow_visual(button_num, real_state)
                    return
        
        print(f"[UI] Не удалось восстановить состояние, сбрасываем")
        self.clear_indicator_state(button_num)
        arrow_data["state"] = None
        self.update_rect_indicator_color(button_num)

    def set_indicator_state(self, arrow_number, state):
        print(f"[UI] set_indicator_state: {arrow_number} -> {state}")
        
        if arrow_number not in self.arrow_states:
            print(f"[UI] ОШИБКА: {arrow_number} нет в arrow_states!")
            return
        
        arrow_data = self.arrow_states[arrow_number]
        
        plus_indicator = arrow_data["plus_indicator"]
        minus_indicator = arrow_data["minus_indicator"]
        
        # Сбрасываем оба индикатора в исходное состояние
        for indicator in [plus_indicator, minus_indicator]:
            if hasattr(indicator, 'original_fill') and hasattr(indicator, 'oval'):
                indicator.itemconfig(indicator.oval, fill=indicator.original_fill, outline=indicator.original_outline)
        
        # Подсвечиваем нужный индикатор
        if state == "plus":
            if hasattr(plus_indicator, 'oval'):
                plus_indicator.itemconfig(plus_indicator.oval, fill="#00AA00", outline="#00AA00")
                print(f"[UI] Индикатор ПЛЮС зелёный")
        elif state == "minus":
            if hasattr(minus_indicator, 'oval'):
                minus_indicator.itemconfig(minus_indicator.oval, fill="#DDAA00", outline="#DDAA00")
                print(f"[UI] Индикатор МИНУС жёлтый")
        elif state is None or state == "no_control":
            # Сбрасываем оба индикатора
            for indicator in [plus_indicator, minus_indicator]:
                if hasattr(indicator, 'original_fill') and hasattr(indicator, 'oval'):
                    indicator.itemconfig(indicator.oval, fill=indicator.original_fill, outline=indicator.original_outline)

    def update_rect_indicator_color(self, button_number):
        print(f"[UI] update_rect_indicator_color: {button_number}")
        
        arrow_data = self.arrow_states.get(button_number)
        if not arrow_data:
            print(f"[UI] ОШИБКА: {button_number} нет в arrow_states!")
            return
        
        rect_indicator = arrow_data["rect_indicator"]
        if not hasattr(rect_indicator, 'rect'):
            print(f"[UI] ОШИБКА: rect_indicator нет 'rect'!")
            return
        
        if arrow_data.get("state") in ("no_control", "moving"):
            rect_indicator.itemconfig(rect_indicator.rect, fill="#8B0000", outline="#FF0000")
            print(f"[UI] Таблетка: НЕТ КОНТРОЛЯ / ДВИЖЕТСЯ (красный)")
            return
        
        if self.arrow_bindings.get(button_number) is not None and DraggableMixin.engineer_mode:
            rect_indicator.itemconfig(rect_indicator.rect, fill="#3a6a3a", outline="#3a6a3a")
            print(f"[UI] Таблетка: ПРИВЯЗАНА (зелёный, режим инженера)")
            return
        
        rect_indicator.itemconfig(rect_indicator.rect, 
                                 fill=rect_indicator.original_fill, 
                                 outline=rect_indicator.original_outline)
        print(f"[UI] Таблетка: ИСХОДНЫЙ")

    def clear_indicator_state(self, arrow_number):
        print(f"[UI] clear_indicator_state: {arrow_number}")
        
        if arrow_number not in self.arrow_states:
            return
        
        arrow_data = self.arrow_states[arrow_number]
        plus_indicator = arrow_data["plus_indicator"]
        minus_indicator = arrow_data["minus_indicator"]
        
        for indicator in [plus_indicator, minus_indicator]:
            if hasattr(indicator, 'original_fill') and hasattr(indicator, 'oval'):
                indicator.itemconfig(indicator.oval, fill=indicator.original_fill, outline=indicator.original_outline)

    def get_real_arrow_state(self, arrow):
        if not arrow:
            return None
        
        if hasattr(arrow, 'arrow_type'):
            return arrow.arrow_type
        
        class_name = arrow.__class__.__name__
        if "ARMUpLine" in class_name:
            return "plus"
        elif "ARMLine" in class_name:
            return "minus"
        
        return None

    def send_arrow_command(self, arrow_number: str, state: str):

        if not self.check_connection():
            return
        
        # Логируем попытку перевода
        if self.ws_client:
            log_msg = f"LOG_INFO_Попытка перевода стрелки {arrow_number} в {state}"
            self.ws_client.send_command("set_route", route=log_msg)
        
        # ПРОВЕРКА БЛОКИРОВКИ СТРЕЛКИ 
        if self.lock_manager.is_switch_locked(arrow_number):
            reason = f"Стрелка {arrow_number} заблокирована активным маршрутом"
            self.show_notification(reason, "error")
            if self.ws_client:
                self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
            return
        
        # Проверяем блокировку - если есть активный маршрут, НЕЛЬЗЯ
        if self.lock_manager.active_route_id is not None:
            route_name = self.lock_manager.get_route_display_name(self.lock_manager.active_route_id)
            error_msg = f"Невозможно перевести стрелку {arrow_number} — активен маршрут {route_name}"
            self.show_notification(error_msg, "error")
            if self.ws_client:
                self.ws_client.send_command("set_route", route=f"LOG_ERROR_{error_msg}")
            return
        
        # Проверяем через менеджер блокировок (на случай других блокировок)
        can_translate, reason = self.lock_manager.can_translate_switch(arrow_number)
        if not can_translate:
            self.show_notification(f"{reason}", "error")
            if self.ws_client:
                self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
            return
        
        if arrow_number in self.arrow_states:
            if self.arrow_states[arrow_number].get("command_pending", False):
                self.show_notification(f"Команда для стрелки {arrow_number} уже выполняется...", "warning")
                return
            
            if self.arrow_states[arrow_number].get("controls_disabled", False):
                self.show_notification(f"Стрелка {arrow_number} в состоянии 'Нет контроля'", "warning")
                return
            
            if self.arrow_states[arrow_number].get("state") == "no_control":
                self.show_notification(f"Стрелка {arrow_number} в состоянии 'Нет контроля'", "error")
                return
        
        device = self.device_mapping.get(arrow_number)
        if device:
            method = "MoveToPlus" if state == "plus" else "MoveToMinus"
            self.arrow_states[arrow_number]["command_pending"] = True
            
            self.show_notification(f"Перевод стрелки {arrow_number} в {state}...", "info")
            
            success = self.call_method_on_device(device, method)
            
            def clear_pending():
                if arrow_number in self.arrow_states:
                    self.arrow_states[arrow_number]["command_pending"] = False
            self.root.after(2000, clear_pending)

    def set_arrow_state(self, arrow_number, state):
        self.send_arrow_command(arrow_number, state)

    def set_arrow_state_no_control(self, arrow_number):
        if not self.check_connection():
            return
        
        # Логируем попытку установки "Нет контроля"
        if self.ws_client:
            log_msg = f"LOG_INFO_Попытка установки 'Нет контроля' для стрелки {arrow_number}"
            self.ws_client.send_command("set_route", route=log_msg)
        
        device = self.device_mapping.get(arrow_number)
        if device:
            self.call_method_on_device(device, "setnocontrol")
            self.show_notification(f"Команда 'Нет контроля' для стрелки {arrow_number} отправлена", "info")
        else:
            self.show_notification(f"Устройство {arrow_number} не найдено", "error")

    def exit_no_control(self, arrow_number):
        if not self.check_connection():
            return
        
        # Логируем выход из "Нет контроля"
        if self.ws_client:
            log_msg = f"LOG_INFO_Выход из 'Нет контроля' для стрелки {arrow_number}"
            self.ws_client.send_command("set_route", route=log_msg)
        
        device = self.device_mapping.get(arrow_number)
        if device:
            self.call_method_on_device(device, "setnocontrol")
            self.show_notification(f"Выход из 'Нет контроля' для стрелки {arrow_number} отправлен", "info")
            self._disable_arrow_controls(arrow_number, True)
            self.root.after(5000, lambda: self._enable_arrow_controls(arrow_number))
        else:
            self.show_notification(f"Устройство {arrow_number} не найдено", "error")

    def send_train_signal_command(self, button_name: str, is_cancel: bool = False):
        if not self.check_connection():
            return
        
        # Логируем команду поездного сигнала
        if self.ws_client:
            action = "Отмена" if is_cancel else "Нажатие"
            log_msg = f"LOG_INFO_{action} на поездной сигнал {button_name}"
            self.ws_client.send_command("set_route", route=log_msg)
        
        device = self.device_mapping.get(button_name)
        if device:
            method = "PressTrainCancelButton" if is_cancel else "PressTrainRouteButton"
            self.call_method_on_device(device, method)

    def send_shunting_signal_command(self, button_name: str, command: str):
        if not self.check_connection():
            return
        
        # Логируем команду маневрового сигнала
        if self.ws_client:
            action_map = {
                "OpenShunting": "Открытие маневрового",
                "OpenCallOn": "Открытие пригласительного",
                "CloseSignal": "Закрытие сигнала"
            }
            action = action_map.get(command, command)
            log_msg = f"LOG_INFO_{action} на {button_name}"
            self.ws_client.send_command("set_route", route=log_msg)
        
        device = self.device_mapping.get(button_name)
        if device:
            self.call_method_on_device(device, command)

    def control_invite_signal_with_dialog(self, button_name: str):
  
        # Проверяем, активен ли уже сигнал (белое мигание)
        if self.invite_states.get(button_name, {}).get("active", False):
            # Если активен — выключаем (возвращаем в красный)
            self.deactivate_invite_signal(button_name)
            return
        
        # Иначе показываем диалог подтверждения
        self.show_invite_confirmation_dialog(button_name)

    def show_invite_confirmation_dialog(self, button_name: str):

        dialog = tk.Toplevel(self.root)
        dialog.title("Подтверждение включения пригласительного сигнала")
        dialog.geometry("500x250")
        dialog.configure(bg="#2d2d2d")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 500) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 250) // 2
        dialog.geometry(f"+{x}+{y}")
        
        border_frame = tk.Frame(dialog, bg="#555555", highlightbackground="#888888", highlightcolor="#888888", highlightthickness=1)
        border_frame.pack(fill="both", expand=True, padx=2, pady=2)
        
        main_frame = tk.Frame(border_frame, bg="#2d2d2d")
        main_frame.pack(fill="both", expand=True, padx=25, pady=20)
        
        warning_label = tk.Label(
            main_frame,
            text="⚠️",
            font=("Arial", 42),
            bg="#2d2d2d",
            fg="#FFA500"
        )
        warning_label.pack(pady=(5, 10))
        
        message_label = tk.Label(
            main_frame,
            text=f"Вы действительно хотите включить\nпригласительный сигнал {button_name}?",
            font=("Times New Roman", 16),
            bg="#2d2d2d",
            fg="#ffffff",
            justify="center"
        )
        message_label.pack(pady=(5, 20))
        
        button_frame = tk.Frame(main_frame, bg="#2d2d2d")
        button_frame.pack(pady=10)
        
        def on_yes():
            dialog.destroy()
            self.activate_invite_signal(button_name)
        
        def on_no():
            dialog.destroy()
            self.show_notification(f"Включение пригласительного сигнала {button_name} отменено", "info")
        
        yes_btn = tk.Button(
            button_frame,
            text="Да",
            command=on_yes,
            bg="#4CAF50",
            fg="white",
            font=("Times New Roman", 13, "bold"),
            padx=40,
            pady=10,
            relief="flat",
            cursor="hand2",
            activebackground="#45a049",
            width=10
        )
        yes_btn.pack(side="left", padx=20)
        
        no_btn = tk.Button(
            button_frame,
            text="Нет",
            command=on_no,
            bg="#f44336",
            fg="white",
            font=("Times New Roman", 13, "bold"),
            padx=40,
            pady=10,
            relief="flat",
            cursor="hand2",
            activebackground="#d32f2f",
            width=10
        )
        no_btn.pack(side="left", padx=20)
        
        dialog.bind("<Return>", lambda e: on_yes())
        dialog.bind("<Escape>", lambda e: on_no())

    def activate_invite_signal(self, button_name: str):

        signal = self.invite_signal_bindings.get(button_name)
        if not signal:
            self.show_notification(f"Сигнал {button_name} не привязан", "error")
            return
        
        # Проверяем, не активен ли уже
        if self.invite_states.get(button_name, {}).get("active", False):
            return
        
        # Логируем включение пригласительного
        if self.ws_client:
            log_msg = f"LOG_INFO_Включение пригласительного сигнала {button_name}"
            self.ws_client.send_command("set_route", route=log_msg)
        
        # Отправляем команду на сервер
        device = self.device_mapping.get(button_name)
        if device and self.connection_status:
            self.call_method_on_device(device, "OpenCallOn")
        
        # Включаем мигание белым
        self._start_invite_blinking(signal, button_name)
        
        # Обновляем состояние
        self.invite_states[button_name]["active"] = True
        
        self.show_notification(f"Пригласительный сигнал {button_name} включён (белое мигание)", "success")

    def deactivate_invite_signal(self, button_name: str):

        signal = self.invite_signal_bindings.get(button_name)
        if not signal:
            return
        
        # Логируем выключение пригласительного
        if self.ws_client:
            log_msg = f"LOG_INFO_Выключение пригласительного сигнала {button_name}"
            self.ws_client.send_command("set_route", route=log_msg)
        
        # Останавливаем мигание
        self._stop_invite_blinking(button_name)
        
        # Возвращаем в красный
        self.set_signal_color(signal, "red", force=True)
        
        # Обновляем состояние
        self.invite_states[button_name]["active"] = False
        
        # Отправляем команду закрытия на сервер
        device = self.device_mapping.get(button_name)
        if device and self.connection_status:
            self.call_method_on_device(device, "CloseSignal")
        
        self.show_notification(f"Пригласительный сигнал {button_name} выключен", "info")

    def _start_invite_blinking(self, signal, button_name: str):

        # Останавливаем предыдущее мигание
        self._stop_invite_blinking(button_name)
        
        if not hasattr(signal, '_invite_blink_state'):
            signal._invite_blink_state = {"active": False, "id": None, "visible": True}
        
        signal._invite_blink_state["active"] = True
        signal._invite_blink_state["visible"] = True
        
        # Для поездного: гасим lamp2[1] (ближний к палочке) в чёрный на время пригласительного
        if isinstance(signal, (DoubleSignal, DoubleSignalMirrored)):
            if hasattr(signal, 'lamps') and len(signal.lamps) >= 2:
                try:
                    signal.canvas.itemconfig(signal.lamps[1], fill="black")
                except:
                    pass
        
        def blink():
            if not hasattr(signal, '_invite_blink_state') or not signal._invite_blink_state.get("active", False):
                return
            
            if not signal or signal not in elements:
                return
            
            # Переключаем lamp1[0] между белым и чёрным
            current_color = "white" if signal._invite_blink_state.get("visible", False) else "black"
            signal._invite_blink_state["visible"] = not signal._invite_blink_state.get("visible", False)
            
            if hasattr(signal, 'lamps'):
                if isinstance(signal, (DoubleSignal, DoubleSignalMirrored)):
                    # Пригласительный: мигает только lamp1[0] (дальний от палочки)
                    # lamp2[1] остаётся чёрным всё время
                    if len(signal.lamps) >= 1:
                        try:
                            signal.canvas.itemconfig(signal.lamps[0], fill=current_color)
                        except:
                            pass
                else:
                    for lamp in signal.lamps:
                        try:
                            signal.canvas.itemconfig(lamp, fill=current_color)
                        except:
                            pass
            elif hasattr(signal, 'lamp'):
                try:
                    signal.canvas.itemconfig(signal.lamp, fill=current_color)
                except:
                    pass
            
            if signal._invite_blink_state.get("active", False):
                signal._invite_blink_state["id"] = self.root.after(500, blink)
        
        blink()

    def _stop_invite_blinking(self, button_name: str):

        signal = self.invite_signal_bindings.get(button_name)
        if not signal:
            return
        
        if hasattr(signal, '_invite_blink_state') and signal._invite_blink_state.get("id"):
            try:
                self.root.after_cancel(signal._invite_blink_state["id"])
            except:
                pass
            signal._invite_blink_state["id"] = None
            signal._invite_blink_state["active"] = False
        
        # Возвращаем lamp1[0] в чёрный и lamp2[1] в красный после выключения пригласительного
        if signal and isinstance(signal, (DoubleSignal, DoubleSignalMirrored)):
            if hasattr(signal, 'lamps'):
                if len(signal.lamps) >= 1:
                    try:
                        signal.canvas.itemconfig(signal.lamps[0], fill="black")
                    except:
                        pass
                if len(signal.lamps) >= 2:
                    try:
                        signal.canvas.itemconfig(signal.lamps[1], fill="red")
                    except:
                        pass

    def control_invite_signal(self, button_name):
        # Этот метод теперь вызывает новый диалог
        self.control_invite_signal_with_dialog(button_name)

    def update_invite_buttons_colors(self):
        for button_name, signal in self.invite_signal_bindings.items():
            btn = self.invite_buttons.get(button_name)
            if btn and hasattr(btn, 'original_fill'):
                # Проверяем, активен ли сигнал
                if self.invite_states.get(button_name, {}).get("active", False):
                    # Если активен — оставляем стандартный цвет (НЕ белый)
                    pass
                else:
                    # Иначе — стандартный
                    if DraggableMixin.engineer_mode and signal is not None:
                        btn.original_fill = "#3a6a3a"
                    else:
                        btn.original_fill = "#4a4a4a"
                    btn.pressed_fill = "#2a2a2a"
                
                if hasattr(btn, 'oval'):
                    btn.itemconfig(btn.oval, fill=btn.original_fill)

    def create_invite_block(self, parent):
        btn_frame = tk.Frame(parent, bg="#2d2d2d")
        btn_frame.pack(expand=True, pady=5)
        
        self.invite_buttons = {}
        
        btn_n = self.create_round_button(
            btn_frame, "Н", 
            command=lambda: self.control_invite_signal_with_dialog("Н"), 
            size=38
        )
        self.invite_buttons["Н"] = btn_n
        
        btn_ch1 = self.create_round_button(
            btn_frame, "Ч1", 
            command=lambda: self.control_invite_signal_with_dialog("Ч1"), 
            size=38
        )
        self.invite_buttons["Ч1"] = btn_ch1
        
        btn_ch2 = self.create_round_button(
            btn_frame, "Ч2", 
            command=lambda: self.control_invite_signal_with_dialog("Ч2"), 
            size=38
        )
        self.invite_buttons["Ч2"] = btn_ch2

    def send_invite_signal_command(self, button_name: str):
        if not self.check_connection():
            return
        
        device = self.device_mapping.get(button_name)
        if device:
            self.call_method_on_device(device, "OpenCallOn")

    def send_route_command(self, route_name: str, is_set: bool = True):
        if not self.check_connection():
            return
        
        # Логируем команду маршрута
        if self.ws_client:
            action = "Установка" if is_set else "Снятие"
            log_msg = f"LOG_INFO_{action} маршрута {route_name}"
            self.ws_client.send_command("set_route", route=log_msg)
        
        if is_set:
            self.send_command_to_server("set_route", route=route_name)
        else:
            self.send_command_to_server("release_route", route=route_name)

    def close_shunting_signal(self, button_name: str):
        if not self.check_connection():
            return
        
        # Логируем закрытие маневрового
        if self.ws_client:
            log_msg = f"LOG_INFO_Закрытие маневрового сигнала {button_name}"
            self.ws_client.send_command("set_route", route=log_msg)
        
        device = self.device_mapping.get(button_name)
        if device:
            self.call_method_on_device(device, "CloseSignal")
            self.show_notification(f"Команда закрытия маневрового {button_name} отправлена", "info")
        else:
            self.show_notification(f"Устройство {button_name} не найдено", "error")

    def show_arrow_context_menu(self, event, arrow_number):
        menu = tk.Menu(self.root, tearoff=0, bg="#333333", fg="white")
        
        if getattr(self, 'route_editor_mode', False):
            menu.add_command(label=" Выбрать эту стрелку для маршрута", 
                            command=lambda: self.on_arrow_click_for_route(arrow_number))
            menu.add_separator()
        
        if getattr(self, 'full_route_editor_mode', False):
            if self.fr_selected_section:
                menu.add_command(label="Добавить стрелку в маршрут (из секции)",
                                 command=lambda: self.on_arrow_click_for_route(arrow_number))
            else:
                menu.add_command(label="Добавить в маршрут - ПЛЮС (+)",
                                 command=lambda: self.fr_add_arrow_direct(arrow_number, "plus"))
                menu.add_command(label="Добавить в маршрут - МИНУС (−)",
                                 command=lambda: self.fr_add_arrow_direct(arrow_number, "minus"))
            menu.add_separator()
        
        bound_arrow = self.arrow_bindings.get(arrow_number)
        
        is_bound = False
        if bound_arrow is not None:
            try:
                if bound_arrow in elements:
                    is_bound = True
                else:
                    for idx, elem in enumerate(elements):
                        if hasattr(elem, 'arrow_type') and hasattr(elem, 'name') and elem.name == arrow_number:
                            bound_arrow = elem
                            self.arrow_bindings[arrow_number] = elem
                            is_bound = True
                            break
            except Exception as e:
                is_bound = False
        
        if not is_bound:
            for idx, elem in enumerate(elements):
                if hasattr(elem, 'arrow_type') and hasattr(elem, 'name') and elem.name == arrow_number:
                    bound_arrow = elem
                    self.arrow_bindings[arrow_number] = elem
                    is_bound = True
                    break
        
        if is_bound:
            menu.add_command(label="Перевести в плюс +", 
                            command=lambda: self.set_arrow_state(arrow_number, "plus"))
            menu.add_command(label="Перевести в минус -", 
                            command=lambda: self.set_arrow_state(arrow_number, "minus"))
            menu.add_separator()
            
            current_state = self.arrow_states[arrow_number].get("state")
            if current_state == "no_control":
                menu.add_command(
                    label="🔓 Выйти из нет контроля", 
                    command=lambda: self.exit_no_control(arrow_number)
                )
            else:
                menu.add_command(
                    label="🔒 Нет контроля", 
                    command=lambda: self.set_arrow_state_no_control(arrow_number)
                )
            menu.add_separator()
            
            if not self.arrow_states[arrow_number].get("indicator_enabled", True):
                menu.add_command(label="Включить индикацию", 
                                command=lambda: self.enable_indication(arrow_number))
            else:
                menu.add_command(label="Выключить индикацию", 
                                command=lambda: self.clear_arrow_state(arrow_number))
            
            try:
                if bound_arrow:
                    real_state = self.get_real_arrow_state(bound_arrow)
                    if real_state == "plus":
                        current_state_display = "ПЛЮС"
                    elif real_state == "minus":
                        current_state_display = "МИНУС"
                    else:
                        current_state_display = self.arrow_states[arrow_number]["state"] or "НЕИЗВЕСТНО"
                else:
                    current_state_display = self.arrow_states[arrow_number]["state"] or "НЕИЗВЕСТНО"
            except Exception as e:
                current_state_display = self.arrow_states[arrow_number]["state"] or "НЕИЗВЕСТНО"
            
            menu.add_separator()
            menu.add_command(label=f"Текущее состояние: {current_state_display}", state="disabled")
            
            indicator_status = "ВКЛ" if self.arrow_states[arrow_number].get("indicator_enabled", True) else "ВЫКЛ"
            menu.add_command(label=f"Индикация: {indicator_status}", state="disabled")
        
        else:
            menu.add_command(label="Стрелка не привязана", state="disabled")
            
            if DraggableMixin.engineer_mode:
                menu.add_command(label="Привяжите стрелку (ПКМ на таблетке)", state="disabled")
            else:
                menu.add_command(label="Войдите в режим инженера для привязки", state="disabled")
        
        try:
            menu.post(event.x_root, event.y_root)
        except Exception as e:
            pass    

    def clear_arrow_state(self, arrow_number):
        arrow_data = self.arrow_states[arrow_number]
        
        if arrow_data["animation_id"]:
            try:
                self.root.after_cancel(arrow_data["animation_id"])
            except:
                pass
            arrow_data["animation_id"] = None
        
        bound_arrow = self.arrow_bindings.get(arrow_number)
        if bound_arrow and bound_arrow in elements:
            from animation import stop_animation_for_arrow
            stop_animation_for_arrow(bound_arrow)
        
        arrow_data["indicator_enabled"] = False
        
        current_state = arrow_data.get("state")
        
        if current_state == "no_control":
            arrow_data["saved_real_state"] = "no_control"
        elif bound_arrow and bound_arrow in elements:
            real_state = self.get_real_arrow_state(bound_arrow)
            if real_state:
                arrow_data["saved_real_state"] = real_state
            else:
                arrow_data["saved_real_state"] = None
        else:
            arrow_data["saved_real_state"] = None
        
        arrow_data["state"] = None
        self.clear_indicator_state(arrow_number)
        
        rect_indicator = arrow_data["rect_indicator"]
        if hasattr(rect_indicator, 'rect'):
            rect_indicator.itemconfig(rect_indicator.rect, fill=rect_indicator.original_fill, outline=rect_indicator.original_outline)

    def enable_indication(self, arrow_number):
        arrow_data = self.arrow_states[arrow_number]
        
        if arrow_data.get("indicator_enabled", True):
            return
        
        arrow_data["indicator_enabled"] = True
        saved_state = arrow_data.get("saved_real_state")
        
        if saved_state == "no_control":
            arrow_data["state"] = "no_control"
            self.update_rect_indicator_color(arrow_number)
            self.clear_indicator_state(arrow_number)
            arrow_data["saved_real_state"] = None
            return
        elif saved_state:
            arrow_data["state"] = saved_state
            self.set_indicator_state(arrow_number, saved_state)
            self.update_rect_indicator_color(arrow_number)
            arrow_data["saved_real_state"] = None
            return
        else:
            bound_arrow = self.arrow_bindings.get(arrow_number)
            if bound_arrow and bound_arrow in elements:
                real_state = self.get_real_arrow_state(bound_arrow)
                if real_state:
                    arrow_data["state"] = real_state
                    self.set_indicator_state(arrow_number, real_state)
                else:
                    self.clear_indicator_state(arrow_number)
                    arrow_data["state"] = None
            else:
                self.clear_indicator_state(arrow_number)
                arrow_data["state"] = None
            
            self.update_rect_indicator_color(arrow_number)

    def control_train_signal(self, button_name):
        if not self.check_connection():
            return
        
        # Логируем нажатие на поездной сигнал
        if self.ws_client:
            log_msg = f"LOG_INFO_Нажатие на поездной сигнал {button_name}"
            self.ws_client.send_command("set_route", route=log_msg)
        
        print(f"[UI] control_train_signal: button_name={button_name}, selected_route_start={self.selected_route_start}")
        
        if self.selected_route_start is not None:
            start = self.selected_route_start
            end = button_name
            
            print(f"[UI] Проверка маршрута: start={start}, end={end}")
            
            if start == "Н" and end == "Ч1":
                print("[UI] Активация полного маршрута FR_1_1 (Н → М6 через Ч1)")
                
                # Логируем активацию маршрута
                if self.ws_client:
                    self.ws_client.send_command("set_route", route=f"LOG_INFO_Активация маршрута Н→Ч1")
                
                # Проверяем блокировку
                can_activate, reason = self.lock_manager.can_activate_route("FR_1_1")
                if not can_activate:
                    self.show_notification(f"{reason}", "error")
                    if self.ws_client:
                        self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                    self.selected_route_start = None
                    self.selected_route_end = None
                    return
                
                self.full_route_system.activate("1", route_id="FR_1_1", color="#FFD700")
                
                # Регистрируем блокировку
                for route in self.full_route_system.routes:
                    if route.route_id.startswith("FR_1_1"):
                        self.lock_manager.activate_route(route, "FR_1_1")
                        break
                
                self.selected_route_start = None
                self.selected_route_end = None
                return
            
            elif start == "Н" and end == "Ч2":
                print("[UI] Активация полного маршрута FR_1_0 (Н → М4 через Ч2)")
                
                # Логируем активацию маршрута
                if self.ws_client:
                    self.ws_client.send_command("set_route", route=f"LOG_INFO_Активация маршрута Н→Ч2")
                
                # Проверяем блокировку
                can_activate, reason = self.lock_manager.can_activate_route("FR_1_0")
                if not can_activate:
                    self.show_notification(f"{reason}", "error")
                    if self.ws_client:
                        self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                    self.selected_route_start = None
                    self.selected_route_end = None
                    return
                
                self.full_route_system.activate("1", route_id="FR_1_0", color="#FFD700")
                
                # Регистрируем блокировку
                for route in self.full_route_system.routes:
                    if route.route_id.startswith("FR_1_0"):
                        self.lock_manager.activate_route(route, "FR_1_0")
                        break
                
                self.selected_route_start = None
                self.selected_route_end = None
                return
            
            elif start == "М2" and end == "М4":
                print("[UI] Активация полного маршрута FR_2-4_3 (М2 → М4)")
                
                # Логируем активацию маршрута
                if self.ws_client:
                    self.ws_client.send_command("set_route", route=f"LOG_INFO_Активация маршрута М2→М4")
                
                # Проверяем блокировку
                can_activate, reason = self.lock_manager.can_activate_route("FR_2-4_3")
                if not can_activate:
                    self.show_notification(f"{reason}", "error")
                    if self.ws_client:
                        self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                    self.selected_route_start = None
                    self.selected_route_end = None
                    return
                
                self.full_route_system.activate("2-4", route_id="FR_2-4_3", color="#FFD700")
                
                # Регистрируем блокировку
                for route in self.full_route_system.routes:
                    if route.route_id.startswith("FR_2-4_3"):
                        self.lock_manager.activate_route(route, "FR_2-4_3")
                        break
                
                self.selected_route_start = None
                self.selected_route_end = None
                return
            
            elif start == "М2" and end == "М6":
                print("[UI] Активация полного маршрута FR_2-4_2 (М2 → М6)")
                
                # Логируем активацию маршрута
                if self.ws_client:
                    self.ws_client.send_command("set_route", route=f"LOG_INFO_Активация маршрута М2→М6")
                
                # Проверяем блокировку
                can_activate, reason = self.lock_manager.can_activate_route("FR_2-4_2")
                if not can_activate:
                    self.show_notification(f"{reason}", "error")
                    if self.ws_client:
                        self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                    self.selected_route_start = None
                    self.selected_route_end = None
                    return
                
                self.full_route_system.activate("2-4", route_id="FR_2-4_2", color="#FFD700")
                
                # Регистрируем блокировку
                for route in self.full_route_system.routes:
                    if route.route_id.startswith("FR_2-4_2"):
                        self.lock_manager.activate_route(route, "FR_2-4_2")
                        break
                
                self.selected_route_start = None
                self.selected_route_end = None
                return
            
            elif start == "М2" and end == "М8":
                print("[UI] Активация полного маршрута FR_6_5 (М2 → М8)")
                
                # Логируем активацию маршрута
                if self.ws_client:
                    self.ws_client.send_command("set_route", route=f"LOG_INFO_Активация маршрута М2→М8")
                
                # Проверяем блокировку
                can_activate, reason = self.lock_manager.can_activate_route("FR_6_5")
                if not can_activate:
                    self.show_notification(f"{reason}", "error")
                    if self.ws_client:
                        self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                    self.selected_route_start = None
                    self.selected_route_end = None
                    return
                
                self.full_route_system.activate("6", route_id="FR_6_5", color="#FFD700")
                
                # Регистрируем блокировку
                for route in self.full_route_system.routes:
                    if route.route_id.startswith("FR_6_5"):
                        self.lock_manager.activate_route(route, "FR_6_5")
                        break
                
                self.selected_route_start = None
                self.selected_route_end = None
                return
            
            elif start == "М2" and end == "М10":
                print("[UI] Активация полного маршрута FR_6_6 (М2 → М10)")
                
                # Логируем активацию маршрута
                if self.ws_client:
                    self.ws_client.send_command("set_route", route=f"LOG_INFO_Активация маршрута М2→М10")
                
                # Проверяем блокировку
                can_activate, reason = self.lock_manager.can_activate_route("FR_6_6")
                if not can_activate:
                    self.show_notification(f"{reason}", "error")
                    if self.ws_client:
                        self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                    self.selected_route_start = None
                    self.selected_route_end = None
                    return
                
                self.full_route_system.activate("6", route_id="FR_6_6", color="#FFD700")
                
                # Регистрируем блокировку
                for route in self.full_route_system.routes:
                    if route.route_id.startswith("FR_6_6"):
                        self.lock_manager.activate_route(route, "FR_6_6")
                        break
                
                self.selected_route_start = None
                self.selected_route_end = None
                return
            
            else:
                print(f"[UI] Маршрут от {start} до {end} не найден")
                self.show_notification(f"Маршрут от {start} до {end} не найден", "error")
                self.selected_route_start = None
                self.selected_route_end = None
                return
        
        if button_name in ["Н", "М2", "М6"]:
            self.selected_route_start = button_name
            self.show_notification(f"Выбран начальный сигнал {button_name}. Выберите конечный.", "info")
            print(f"[UI] Запомнен начальный сигнал: {button_name}")
            return
        
        device = self.device_mapping.get(button_name)
        if device:
            print(f"[UI] Отправка PressTrainRouteButton для {device}")
            self.call_method_on_device(device, "PressTrainRouteButton")
        else:
            self.show_notification(f"Устройство {button_name} не найдено", "error")

    def control_shunting_signal(self, button_name):
        print(f"[UI] control_shunting_signal: button_name={button_name}, selected_route_start={self.selected_route_start}")
        
        # Логируем нажатие на маневровый сигнал
        if self.ws_client:
            log_msg = f"LOG_INFO_Нажатие на маневровый сигнал {button_name}"
            self.ws_client.send_command("set_route", route=log_msg)
        
        if self.selected_route_start is not None:
            start = self.selected_route_start
            end = button_name
            
            print(f"[UI] Проверка маневрового маршрута: start={start}, end={end}")
            
            if start == "М6" and end == "М2":
                print("[UI] Активация маршрута М6 → М2 (через 1Т)")
                
                # Логируем активацию маршрута
                if self.ws_client:
                    self.ws_client.send_command("set_route", route=f"LOG_INFO_Активация маршрута М6→М2")
                
                # Проверяем блокировку
                can_activate, reason = self.lock_manager.can_activate_route("FR_M6_M2")
                if not can_activate:
                    self.show_notification(f"{reason}", "error")
                    if self.ws_client:
                        self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                    self.selected_route_start = None
                    self.selected_route_end = None
                    return
                
                self.full_route_system.activate("2-4", route_id="FR_M6_M2", color="#FFD700")
                
                # Регистрируем блокировку
                for route in self.full_route_system.routes:
                    if route.route_id.startswith("FR_M6_M2"):
                        self.lock_manager.activate_route(route, "FR_M6_M2")
                        break
                
                self.selected_route_start = None
                self.selected_route_end = None
                return
            
            if start in self.route_mapping and end in self.route_mapping[start]:
                route_id = self.route_mapping[start][end]
                print(f"[UI] Активация маршрута {route_id}")
                
                # Логируем активацию маршрута
                if self.ws_client:
                    self.ws_client.send_command("set_route", route=f"LOG_INFO_Активация маршрута {start}→{end}")
                
                # Проверяем блокировку
                if route_id == "M2_M4":
                    can_activate, reason = self.lock_manager.can_activate_route("FR_2-4_3")
                    if not can_activate:
                        self.show_notification(f"{reason}", "error")
                        if self.ws_client:
                            self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                        self.selected_route_start = None
                        self.selected_route_end = None
                        return
                    
                    self.full_route_system.activate("2-4", route_id="FR_2-4_3", color="#FFD700")
                    
                    # Регистрируем блокировку
                    for route in self.full_route_system.routes:
                        if route.route_id.startswith("FR_2-4_3"):
                            self.lock_manager.activate_route(route, "FR_2-4_3")
                            break
                    
                elif route_id == "M2_M6":
                    can_activate, reason = self.lock_manager.can_activate_route("FR_2-4_2")
                    if not can_activate:
                        self.show_notification(f"{reason}", "error")
                        if self.ws_client:
                            self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                        self.selected_route_start = None
                        self.selected_route_end = None
                        return
                    
                    self.full_route_system.activate("2-4", route_id="FR_2-4_2", color="#FFD700")
                    
                    # Регистрируем блокировку
                    for route in self.full_route_system.routes:
                        if route.route_id.startswith("FR_2-4_2"):
                            self.lock_manager.activate_route(route, "FR_2-4_2")
                            break
                    
                elif route_id == "M2_M8":
                    can_activate, reason = self.lock_manager.can_activate_route("FR_6_5")
                    if not can_activate:
                        self.show_notification(f"{reason}", "error")
                        if self.ws_client:
                            self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                        self.selected_route_start = None
                        self.selected_route_end = None
                        return
                    
                    self.full_route_system.activate("6", route_id="FR_6_5", color="#FFD700")
                    
                    # Регистрируем блокировку
                    for route in self.full_route_system.routes:
                        if route.route_id.startswith("FR_6_5"):
                            self.lock_manager.activate_route(route, "FR_6_5")
                            break
                    
                elif route_id == "M2_M10":
                    can_activate, reason = self.lock_manager.can_activate_route("FR_6_6")
                    if not can_activate:
                        self.show_notification(f"{reason}", "error")
                        if self.ws_client:
                            self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                        self.selected_route_start = None
                        self.selected_route_end = None
                        return
                    
                    self.full_route_system.activate("6", route_id="FR_6_6", color="#FFD700")
                    
                    # Регистрируем блокировку
                    for route in self.full_route_system.routes:
                        if route.route_id.startswith("FR_6_6"):
                            self.lock_manager.activate_route(route, "FR_6_6")
                            break
                    
                elif route_id == "M6_M2":
                    can_activate, reason = self.lock_manager.can_activate_route("FR_M6_M2")
                    if not can_activate:
                        self.show_notification(f"{reason}", "error")
                        if self.ws_client:
                            self.ws_client.send_command("set_route", route=f"LOG_ERROR_{reason}")
                        self.selected_route_start = None
                        self.selected_route_end = None
                        return
                    
                    self.full_route_system.activate("2-4", route_id="FR_M6_M2", color="#FFD700")
                    
                    # Регистрируем блокировку
                    for route in self.full_route_system.routes:
                        if route.route_id.startswith("FR_M6_M2"):
                            self.lock_manager.activate_route(route, "FR_M6_M2")
                            break
                    
                else:
                    self.send_route_command(route_id, is_set=True)
                
                self.selected_route_start = None
                self.selected_route_end = None
                return
            
            print(f"[UI] Неизвестный маневровый маршрут: {start} → {end}")
            device = self.device_mapping.get(button_name)
            if device:
                self.call_method_on_device(device, "OpenShunting")
            self.selected_route_start = None
            self.selected_route_end = None
            return
        
        if button_name in ["М2", "М6"]:
            self.selected_route_start = button_name
            self.show_notification(f"Выбран начальный сигнал {button_name}. Выберите конечный.", "info")
            print(f"[UI] Запомнен начальный сигнал: {button_name}")
            return
        
        device = self.device_mapping.get(button_name)
        if device:
            print(f"[UI] Отправка OpenShunting для {device}")
            self.call_method_on_device(device, "OpenShunting")
        else:
            self.show_notification(f"Устройство {button_name} не найдено", "error")

    # ========== НОВЫЕ МЕТОДЫ ДЛЯ РАЗМЫКАНИЯ СЕКЦИЙ ==========
    
    def _get_section_name_by_button(self, button_name: str) -> str:

        mapping = {
            "1": "1 СП",
            "2 - 4": "2 - 4СП",
            "6": "6 СП",
            "НАП": "НАП"
        }
        return mapping.get(button_name)

    def show_section_unlock_dialog(self, button_name: str):

        # Находим секцию по имени кнопки
        section_name = self._get_section_name_by_button(button_name)
        if not section_name:
            self.show_notification(f"Секция для кнопки {button_name} не найдена", "error")
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Подтверждение размыкания секции")
        dialog.geometry("500x250")
        dialog.configure(bg="#2d2d2d")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 500) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 250) // 2
        dialog.geometry(f"+{x}+{y}")
        
        border_frame = tk.Frame(dialog, bg="#555555", highlightbackground="#888888", highlightcolor="#888888", highlightthickness=1)
        border_frame.pack(fill="both", expand=True, padx=2, pady=2)
        
        main_frame = tk.Frame(border_frame, bg="#2d2d2d")
        main_frame.pack(fill="both", expand=True, padx=25, pady=20)
        
        warning_label = tk.Label(
            main_frame,
            text="⚠️",
            font=("Arial", 42),
            bg="#2d2d2d",
            fg="#FFA500"
        )
        warning_label.pack(pady=(5, 10))
        
        message_label = tk.Label(
            main_frame,
            text=f"Вы действительно хотите разомкнуть\nсекцию {section_name}?",
            font=("Times New Roman", 16),
            bg="#2d2d2d",
            fg="#ffffff",
            justify="center"
        )
        message_label.pack(pady=(5, 20))
        
        button_frame = tk.Frame(main_frame, bg="#2d2d2d")
        button_frame.pack(pady=10)
        
        def on_yes():
            dialog.destroy()
            self.unlock_section(button_name)
        
        def on_no():
            dialog.destroy()
            self.show_notification(f"Размыкание секции {section_name} отменено", "info")
        
        yes_btn = tk.Button(
            button_frame,
            text="Да",
            command=on_yes,
            bg="#4CAF50",
            fg="white",
            font=("Times New Roman", 13, "bold"),
            padx=40,
            pady=10,
            relief="flat",
            cursor="hand2",
            activebackground="#45a049",
            width=10
        )
        yes_btn.pack(side="left", padx=20)
        
        no_btn = tk.Button(
            button_frame,
            text="Нет",
            command=on_no,
            bg="#f44336",
            fg="white",
            font=("Times New Roman", 13, "bold"),
            padx=40,
            pady=10,
            relief="flat",
            cursor="hand2",
            activebackground="#d32f2f",
            width=10
        )
        no_btn.pack(side="left", padx=20)
        
        dialog.bind("<Return>", lambda e: on_yes())
        dialog.bind("<Escape>", lambda e: on_no())

    def unlock_section(self, button_name: str):
 
        from config import sections as all_sections
        
        section_name = self._get_section_name_by_button(button_name)
        if not section_name:
            self.show_notification(f"Секция для кнопки {button_name} не найдена", "error")
            return
        
        # Находим секцию
        target_section = None
        for section in all_sections:
            if section.name == section_name:
                target_section = section
                break
        
        if not target_section:
            self.show_notification(f"Секция {section_name} не найдена", "error")
            return
        
        # Проверяем, есть ли элементы в секции
        if not target_section.elements:
            self.show_notification(f"Секция {section_name} пуста", "warning")
            return
        
        # Запускаем анимацию мигания красным для всех элементов секции (3 секунды)
        self._start_section_blinking_red(target_section)
        
        # Через 3 секунды размыкаем секцию
        self.root.after(3000, lambda: self._finalize_section_unlock(target_section, section_name))

    def _start_section_blinking_red(self, section):

        if not hasattr(section, '_blink_state'):
            section._blink_state = {"active": False, "id": None, "visible": True}
        
        section._blink_state["active"] = True
        section._blink_state["visible"] = True
        
        def blink():
            if not hasattr(section, '_blink_state') or not section._blink_state.get("active", False):
                return
            
            color = "#FF0000" if section._blink_state.get("visible", False) else "black"
            section._blink_state["visible"] = not section._blink_state.get("visible", False)
            
            # Меняем цвет всех элементов в секции
            for element in section.elements:
                # Сохраняем оригинальный цвет
                if not hasattr(element, '_original_blink_color'):
                    if hasattr(element, 'fill_color'):
                        element._original_blink_color = element.fill_color
                    else:
                        element._original_blink_color = "black"
                
                # Меняем цвет на красный или чёрный
                if hasattr(element, 'arrow_type'):
                    if element.arrow_type == "minus" and hasattr(element, 'diagonal_fill_ids'):
                        for fill_id in element.diagonal_fill_ids:
                            try:
                                element.canvas.itemconfig(fill_id, fill=color)
                            except:
                                pass
                    elif element.arrow_type == "plus" and hasattr(element, 'horizontal_fill_ids'):
                        for fill_id in element.horizontal_fill_ids:
                            try:
                                element.canvas.itemconfig(fill_id, fill=color)
                            except:
                                pass
                elif hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                    try:
                        element.canvas.itemconfig(element.line_ids[1], fill=color)
                    except:
                        pass
                
                # Меняем цвет текста/имени
                if hasattr(element, 'text_id') and element.text_id:
                    try:
                        element.canvas.itemconfig(element.text_id, fill=color)
                    except:
                        pass
            
            # Меняем цвет названия секции
            if section.section_text_id:
                try:
                    section.canvas.itemconfig(section.section_text_id, fill=color)
                except:
                    pass
            
            if section._blink_state.get("active", False):
                section._blink_state["id"] = self.root.after(500, blink)
        
        blink()

    def _stop_section_blinking(self, section):

        if hasattr(section, '_blink_state') and section._blink_state.get("id"):
            try:
                self.root.after_cancel(section._blink_state["id"])
            except:
                pass
            section._blink_state["id"] = None
            section._blink_state["active"] = False

    def _finalize_section_unlock(self, section, section_name):

        from config import sections as all_sections
        
        # Останавливаем мигание
        self._stop_section_blinking(section)
        
        # Восстанавливаем цвета элементов
        for element in section.elements:
            original_color = getattr(element, '_original_blink_color', 'black')
            if hasattr(element, 'arrow_type'):
                if element.arrow_type == "minus" and hasattr(element, 'diagonal_fill_ids'):
                    for fill_id in element.diagonal_fill_ids:
                        try:
                            element.canvas.itemconfig(fill_id, fill=original_color)
                        except:
                            pass
                elif element.arrow_type == "plus" and hasattr(element, 'horizontal_fill_ids'):
                    for fill_id in element.horizontal_fill_ids:
                        try:
                            element.canvas.itemconfig(fill_id, fill=original_color)
                        except:
                            pass
            elif hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                try:
                    element.canvas.itemconfig(element.line_ids[1], fill=original_color)
                except:
                    pass
            
            if hasattr(element, 'text_id') and element.text_id:
                try:
                    element.canvas.itemconfig(element.text_id, fill="white")
                except:
                    pass
            
            # Очищаем сохранённый цвет
            if hasattr(element, '_original_blink_color'):
                delattr(element, '_original_blink_color')
        
        # Восстанавливаем цвет названия секции
        if section.section_text_id:
            try:
                section.canvas.itemconfig(section.section_text_id, fill="white")
            except:
                pass
        
        # Отвязываем элементы от секции
        section.unbind_elements_from_section()
        
        # Удаляем секцию из списка секций
        if section in all_sections:
            all_sections.remove(section)
        
        # Удаляем название секции с canvas
        if section.section_text_id:
            try:
                section.canvas.delete(section.section_text_id)
                section.section_text_id = None
            except:
                pass
        
        # Сбрасываем состояние кнопки (не подсвечиваем)
        self.set_route_button_state(section_name, False, None)
        
        self.show_notification(f"Секция {section_name} разомкнута. Элементы стали самостоятельными.", "success")
        print(f"[UI] Секция {section_name} разомкнута")

    def set_route_button_state(self, button_name: str, active: bool, color: str = None):

        if button_name in self.route_buttons:
            btn = self.route_buttons[button_name]
            if hasattr(btn, 'oval'):
                # Всегда возвращаем исходный цвет, независимо от active/color
                btn.itemconfig(btn.oval, fill=btn.original_fill)

    def on_route_button_click(self, button_name):
 
        if not self.check_connection():
            return
        
        # Проверяем, не является ли это выбором маршрута (для поездных/маневровых)
        if button_name in ["Н", "М2", "М6"]:
            self.control_train_signal(button_name)
            return
        
        if self.selected_route_start is not None:
            self.control_train_signal(button_name)
            return
        
        # Для секций маршрутов показываем диалог размыкания
        if button_name in ["6", "НАП", "1", "2 - 4"]:
            self.show_section_unlock_dialog(button_name)
            return
        
        if self.full_route_system.has_route_for_button(button_name):
            routes = self.full_route_system.get_routes_for_button(button_name)
            if routes:
                self.route_integration.on_route_activated(routes[0].route_id)
                return
        
        route = self.route_system.get_current_active_route(button_name)
        if route:
            self.route_integration.on_route_activated(route.route_id)

    def on_route_button_right_click(self, event, button_name):

        # Показываем только уведомление, без списка маршрутов
        self.show_notification(f"Нажмите левой кнопкой для размыкания секции {button_name}", "info")

    def create_bottom_panel(self):
        for widget in self.bottom_panel.winfo_children():
            widget.destroy()
        
        self.bottom_panel.configure(bg="#2d2d2d", height=260)
        self.bottom_panel.pack_propagate(False)
        
        top_border = tk.Frame(self.bottom_panel, bg="#555555", height=1)
        top_border.pack(fill="x", side="top")
        
        panel_with_border = tk.Frame(self.bottom_panel, bg="#2d2d2d", highlightbackground="#888888", highlightcolor="#888888", highlightthickness=2)
        panel_with_border.pack(fill="both", expand=True, padx=5, pady=5)
        
        inner_border = tk.Frame(panel_with_border, bg="#2d2d2d", highlightbackground="#555555", highlightcolor="#555555", highlightthickness=1)
        inner_border.pack(fill="both", expand=True, padx=1, pady=1)
        
        main_container = tk.Frame(inner_border, bg="#2d2d2d")
        main_container.pack(fill="both", expand=True, padx=5, pady=5)
        
        blocks = [
            ("СЕКЦИИ МАРШРУТОВ", self.create_sections_block),
            ("ПРИГЛАСИТЕЛЬНЫЙ\nСИГНАЛ", self.create_invite_block),
            ("ПОЕЗДНЫЕ", self.create_train_block),
            ("МАНЕВРОВЫЕ", self.create_shunting_block),
            ("СТРЕЛКИ", self.create_arrows_top_block),
            ("СТРЕЛКИ", self.create_arrows_bottom_block),
        ]
        
        for i, (title, creator) in enumerate(blocks):
            frame = self.create_block_frame(main_container, title)
            creator(frame)
            if i < len(blocks) - 1:
                separator = tk.Frame(main_container, width=2, bg="#555555")
                separator.pack(side="left", fill="y", padx=3, pady=5)

    def create_block_frame(self, parent, title):
        frame = tk.Frame(parent, bg="#2d2d2d")
        frame.pack(side="left", fill="both", expand=True, padx=2, pady=2)
        
        title_label = tk.Label(
            frame, text=title, bg="#2d2d2d", fg="#ffffff",
            font=("Times New Roman", 12, "bold"), justify="center"
        )
        title_label.pack(pady=(0, 8))
        
        content_frame = tk.Frame(frame, bg="#2d2d2d")
        content_frame.pack(fill="both", expand=True)
        
        return content_frame

    def create_sections_block(self, parent):
        btn_frame = tk.Frame(parent, bg="#2d2d2d")
        btn_frame.pack(expand=True, pady=5)
        
        self.route_buttons = {}
        for text in ["6", "НАП", "1", "2 - 4"]:
            btn = self.create_round_button(btn_frame, text, 
                                           command=lambda t=text: self.on_route_button_click(t), 
                                           size=38)
            btn.bind("<ButtonPress-3>",
                     lambda e, t=text: self.on_route_button_right_click(e, t))
            if hasattr(btn, 'text_label') and btn.text_label:
                btn.text_label.bind("<ButtonPress-3>",
                                    lambda e, t=text: self.on_route_button_right_click(e, t))
            self.route_buttons[text] = btn

    def create_train_block(self, parent):
        btn_frame = tk.Frame(parent, bg="#2d2d2d")
        btn_frame.pack(expand=True, pady=5)
        
        top_frame = tk.Frame(btn_frame, bg="#2d2d2d")
        top_frame.pack()
        
        btn_n = self.create_round_button(top_frame, "Н", 
                                          command=lambda: self.control_train_signal("Н"), size=38)
        
        btn_ch1 = self.create_round_button(top_frame, "Ч1", 
                                            command=lambda: self.control_train_signal("Ч1"), size=38)
        
        bottom_frame = tk.Frame(btn_frame, bg="#2d2d2d")
        bottom_frame.pack(pady=(5, 0))
        
        left_spacer = tk.Frame(bottom_frame, bg="#2d2d2d", width=44)
        left_spacer.pack(side="left")
        left_spacer.pack_propagate(False)
        
        btn_ch2 = self.create_round_button(bottom_frame, "Ч2", 
                                            command=lambda: self.control_train_signal("Ч2"), size=38)
        
        self.train_buttons = {
            "Н": btn_n,
            "Ч1": btn_ch1,
            "Ч2": btn_ch2
        }

    def create_shunting_block(self, parent):
        btn_frame = tk.Frame(parent, bg="#2d2d2d")
        btn_frame.pack(expand=True, fill="both", pady=5)
        
        self.shunting_buttons = {}
        
        center_frame = tk.Frame(btn_frame, bg="#2d2d2d")
        center_frame.pack(anchor="center")
        
        row1 = tk.Frame(center_frame, bg="#2d2d2d")
        row1.pack(pady=(5, 2))
        
        for text in ["М1", "М2", "М4", "М6", "М8", "М10"]:
            btn = self.create_small_round_button(row1, text, 
                                                command=lambda t=text: self.control_shunting_signal(t), size=34)
            self.shunting_buttons[text] = btn
        
        row2 = tk.Frame(center_frame, bg="#2d2d2d")
        row2.pack(pady=(2, 5))
        
        spacer = tk.Frame(row2, bg="#2d2d2d", width=176)
        spacer.pack(side="left")
        
        ch_frame = tk.Frame(row2, bg="#2d2d2d")
        ch_frame.pack(side="left")
        
        for text in ["Ч1", "Ч2"]:
            btn = self.create_small_round_button(ch_frame, text,
                                                command=lambda t=text: self.control_train_signal(t), size=34)
            self.shunting_buttons[text] = btn

    def create_round_button(self, parent, text, command=None, size=40):
        container = tk.Frame(parent, bg="#2d2d2d")
        container.pack(side="left", padx=6, pady=4)
        
        text_label = tk.Label(
            container, text=text, bg="#2d2d2d", fg="#ffffff",
            font=("Times New Roman", 10, "bold")
        )
        text_label.pack(pady=(0, 2))
        
        btn_canvas = tk.Canvas(container, width=size, height=size, bg="#2d2d2d", highlightthickness=0)
        btn_canvas.pack()
        
        oval = btn_canvas.create_oval(2, 2, size-2, size-2, fill="#4a4a4a", outline="#777777", width=2)
        
        btn_canvas.oval = oval
        btn_canvas.text = text
        btn_canvas.command = command
        btn_canvas.text_label = text_label
        btn_canvas.is_pressed = False
        btn_canvas.original_fill = "#4a4a4a"
        btn_canvas.pressed_fill = "#2a2a2a"
        btn_canvas.original_outline = "#777777"
        btn_canvas.pressed_outline = "#555555"
        
        def on_press(e):
            if btn_canvas.is_pressed:
                return
            btn_canvas.is_pressed = True
            btn_canvas.move(oval, 2, 2)
            btn_canvas.itemconfig(oval, fill=btn_canvas.pressed_fill, outline=btn_canvas.pressed_outline)
        
        def on_release(e):
            if not btn_canvas.is_pressed:
                return
            btn_canvas.is_pressed = False
            btn_canvas.move(oval, -2, -2)
            btn_canvas.itemconfig(oval, fill=btn_canvas.original_fill, outline=btn_canvas.original_outline)
            if btn_canvas.command:
                btn_canvas.command()
        
        btn_canvas.bind("<ButtonPress-1>", on_press)
        btn_canvas.bind("<ButtonRelease-1>", on_release)
        btn_canvas.bind("<Leave>", lambda e: on_release(e) if btn_canvas.is_pressed else None)
        text_label.bind("<ButtonPress-1>", on_press)
        text_label.bind("<ButtonRelease-1>", on_release)
        
        return btn_canvas

    def create_small_round_button(self, parent, text, command=None, size=34):
        container = tk.Frame(parent, bg="#2d2d2d")
        container.pack(side="left", padx=5, pady=2)
        
        text_label = tk.Label(
            container, text=text, bg="#2d2d2d", fg="#ffffff",
            font=("Times New Roman", 9, "bold")
        )
        text_label.pack(pady=(0, 2))
        
        btn_canvas = tk.Canvas(container, width=size, height=size, bg="#2d2d2d", highlightthickness=0)
        btn_canvas.pack()
        
        oval = btn_canvas.create_oval(2, 2, size-2, size-2, fill="#4a4a4a", outline="#777777", width=2)
        
        btn_canvas.oval = oval
        btn_canvas.text = text
        btn_canvas.command = command
        btn_canvas.text_label = text_label
        btn_canvas.is_pressed = False
        btn_canvas.original_fill = "#4a4a4a"
        btn_canvas.pressed_fill = "#2a2a2a"
        btn_canvas.original_outline = "#777777"
        btn_canvas.pressed_outline = "#555555"
        
        def on_press(e):
            if btn_canvas.is_pressed:
                return
            btn_canvas.is_pressed = True
            btn_canvas.move(oval, 2, 2)
            btn_canvas.itemconfig(oval, fill=btn_canvas.pressed_fill, outline=btn_canvas.pressed_outline)
        
        def on_release(e):
            if not btn_canvas.is_pressed:
                return
            btn_canvas.is_pressed = False
            btn_canvas.move(oval, -2, -2)
            btn_canvas.itemconfig(oval, fill=btn_canvas.original_fill, outline=btn_canvas.original_outline)
            if btn_canvas.command:
                btn_canvas.command()
        
        btn_canvas.bind("<ButtonPress-1>", on_press)
        btn_canvas.bind("<ButtonRelease-1>", on_release)
        btn_canvas.bind("<Leave>", lambda e: on_release(e) if btn_canvas.is_pressed else None)
        text_label.bind("<ButtonPress-1>", on_press)
        text_label.bind("<ButtonRelease-1>", on_release)
        
        return btn_canvas

    def create_clickable_round_button(self, parent, text, command=None, size=40):
        container = tk.Frame(parent, bg="#2d2d2d")
        container.pack(side="left", padx=6, pady=4)
        
        text_label = tk.Label(
            container, text=text, bg="#2d2d2d", fg="#ffffff",
            font=("Times New Roman", 10, "bold")
        )
        text_label.pack(pady=(0, 2))
        
        btn_canvas = tk.Canvas(container, width=size, height=size, bg="#2d2d2d", highlightthickness=0)
        btn_canvas.pack()
        
        oval = btn_canvas.create_oval(2, 2, size-2, size-2, fill="#4a4a4a", outline="#777777", width=2)
        
        btn_canvas.oval = oval
        btn_canvas.text = text
        btn_canvas.command = command
        btn_canvas.text_label = text_label
        btn_canvas.original_fill = "#4a4a4a"
        btn_canvas.pressed_fill = "#2a2a2a"
        btn_canvas.original_outline = "#777777"
        btn_canvas.pressed_outline = "#555555"
        
        def on_press(e):
            btn_canvas.itemconfig(oval, fill=btn_canvas.pressed_fill, outline=btn_canvas.pressed_outline)
            def restore():
                btn_canvas.itemconfig(oval, fill=btn_canvas.original_fill, outline=btn_canvas.original_outline)
                if btn_canvas.command:
                    btn_canvas.command()
            btn_canvas.after(200, restore)
        
        btn_canvas.bind("<ButtonPress-1>", on_press)
        text_label.bind("<ButtonPress-1>", on_press)
        btn_canvas.bind("<Leave>", lambda e: None)
        
        return btn_canvas

    def create_rect_indicator(self, parent, text, width=42, height=12):
        container = tk.Frame(parent, bg="#2d2d2d")
        container.pack(side="left", padx=3, pady=2)
        
        btn_canvas = tk.Canvas(container, width=width, height=height, 
                               bg="#2d2d2d", highlightthickness=0)
        btn_canvas.pack()
        
        def create_rounded_rect(canvas, x1, y1, x2, y2, radius, **kwargs):
            points = []
            points.extend([x1 + radius, y1, x2 - radius, y1])
            points.extend([x2 - radius, y1, x2, y1, x2, y1 + radius])
            points.extend([x2, y1 + radius, x2, y2 - radius])
            points.extend([x2, y2 - radius, x2, y2, x2 - radius, y2])
            points.extend([x2 - radius, y2, x1 + radius, y2])
            points.extend([x1 + radius, y2, x1, y2, x1, y2 - radius])
            points.extend([x1, y2 - radius, x1, y1 + radius])
            points.extend([x1, y1 + radius, x1, y1, x1 + radius, y1])
            return canvas.create_polygon(points, smooth=True, **kwargs)
        
        radius = height // 2 + 2 
        
        rect = create_rounded_rect(btn_canvas, 1, 1, width-2, height-2, radius, 
                                    fill="#4a4a4a", outline="#777777", width=1.5)
        
        btn_canvas.rect = rect
        btn_canvas.text = text
        btn_canvas.original_fill = "#4a4a4a"
        btn_canvas.original_outline = "#777777"
        
        return btn_canvas

    def create_circle_indicator(self, parent, text, size=24):
        container = tk.Frame(parent, bg="#2d2d2d")
        container.pack(side="left", padx=3, pady=2)
        
        btn_canvas = tk.Canvas(container, width=size, height=size, bg="#2d2d2d", highlightthickness=0)
        btn_canvas.pack()
        
        oval = btn_canvas.create_oval(1, 1, size-2, size-2, fill="#4a4a4a", outline="#777777", width=1.5)
        
        btn_canvas.oval = oval
        btn_canvas.text = text
        btn_canvas.original_fill = "#4a4a4a"
        btn_canvas.original_outline = "#777777"
        
        text_label = tk.Label(
            container, text=text, bg="#2d2d2d", fg="#ffffff",
            font=("Times New Roman", 8, "bold")
        )
        text_label.pack(pady=(1, 0))
        
        return btn_canvas

    def show_arrow_bind_menu(self, event, button_number):
        if not DraggableMixin.engineer_mode:
            menu = tk.Menu(self.root, tearoff=0, bg="#333333", fg="white")
            menu.add_command(label="Доступно только в режиме инженера", state="disabled")
            menu.post(event.x_root, event.y_root)
            return
        
        menu = tk.Menu(self.root, tearoff=0, bg="#333333", fg="white")
        
        current_arrow = self.arrow_bindings.get(button_number)
        if current_arrow is not None:
            menu.add_command(label=f"Отвязать стрелку {button_number}", 
                            command=lambda: self.unbind_arrow(button_number))
            menu.add_separator()
        
        from config import elements
        arrows = []
        for idx, element in enumerate(elements):
            if hasattr(element, 'arrow_type'):
                arrow_name = getattr(element, 'name', '')
                if not arrow_name:
                    if hasattr(element, 'section') and element.section:
                        arrow_name = element.section.name
                    else:
                        arrow_name = f"Стрелка {idx+1}"
                
                arrow_type = getattr(element, 'arrow_type', 'unknown')
                type_text = "плюс" if arrow_type == "plus" else "минус"
                display_name = f"{arrow_name} [{type_text}]"
                arrows.append((element, display_name))
                menu.add_command(label=display_name, 
                               command=lambda a=element, bn=button_number: self.bind_arrow(bn, a))
        
        if not arrows:
            menu.add_command(label="Нет стрелок на схеме", state="disabled")
        
        menu.post(event.x_root, event.y_root)

    def bind_arrow(self, button_number, arrow):
        if not DraggableMixin.engineer_mode:
            return
        
        for btn, bound_arrow in self.arrow_bindings.items():
            if bound_arrow == arrow and btn != button_number:
                return
        
        if self.arrow_bindings[button_number] is not None:
            self.unbind_arrow(button_number)
        
        self.arrow_bindings[button_number] = arrow
        self.arrow_states[button_number]["indicator_enabled"] = True
        self.update_rect_indicator_color(button_number)
        self.sync_arrow_state_from_element(button_number, arrow)

    def unbind_arrow(self, button_number):
        if not DraggableMixin.engineer_mode:
            return
        
        if self.arrow_bindings.get(button_number) is None:
            return
        
        self.arrow_bindings[button_number] = None
        self.update_rect_indicator_color(button_number)
        self.clear_arrow_state(button_number)

    def sync_arrow_state_from_element(self, button_number, arrow):
        arrow_data = self.arrow_states[button_number]
        
        if not arrow_data.get("indicator_enabled", True):
            real_state = self.get_real_arrow_state(arrow)
            if real_state:
                arrow_data["saved_real_state"] = real_state
            return
        
        if arrow_data.get("_syncing", False):
            return
        
        arrow_data["_syncing"] = True
        
        try:
            if arrow_data["state"] == "no_control":
                return
            
            real_state = self.get_real_arrow_state(arrow)
            
            if real_state == "plus":
                if arrow_data["state"] != "plus":
                    self.set_indicator_state(button_number, "plus")
                    arrow_data["state"] = "plus"
                    self._sync_arrow_visual(button_number, "plus")
            elif real_state == "minus":
                if arrow_data["state"] != "minus":
                    self.set_indicator_state(button_number, "minus")
                    arrow_data["state"] = "minus"
                    self._sync_arrow_visual(button_number, "minus")
            else:
                if arrow_data["state"] is not None:
                    self.clear_indicator_state(button_number)
                    arrow_data["state"] = None
            
            self.update_rect_indicator_color(button_number)
        finally:
            arrow_data["_syncing"] = False

    def show_bind_train_signal_menu(self, button_name):
        if not DraggableMixin.engineer_mode:
            return
        
        menu = tk.Menu(self.root, tearoff=0, bg="#333333", fg="white")
        
        from config import elements
        signals = []
        for element in elements:
            if isinstance(element, (SingleSignal, SingleSignalMirrored, DoubleSignal, DoubleSignalMirrored)):
                signal_name = element.name if element.name else f"Без имени (id:{id(element)})"
                signals.append((element, signal_name))
        
        if not signals:
            menu.add_command(label="Нет светофоров на схеме", state="disabled")
        else:
            if self.train_signal_bindings.get(button_name) is not None:
                menu.add_command(
                    label="Отвязать светофор",
                    command=lambda: self.unbind_train_button(button_name)
                )
                menu.add_separator()
            
            for signal, signal_name in signals:
                is_bound = self.train_signal_bindings.get(button_name) == signal
                label = f"✓ {signal_name}" if is_bound else f"  {signal_name}"
                menu.add_command(
                    label=label,
                    command=lambda s=signal, bn=button_name: self.bind_train_button(bn, s)
                )
        
        menu.post(self.root.winfo_pointerx(), self.root.winfo_pointery())

    def bind_train_button(self, button_name, signal):
        if not DraggableMixin.engineer_mode:
            return
        
        self.train_signal_bindings[button_name] = signal
        print(f"[UI] Привязан поездной сигнал {button_name} (цвет НЕ изменён, ожидается от сервера)")
        self.update_train_buttons_colors()

    def unbind_train_button(self, button_name):
        if not DraggableMixin.engineer_mode:
            return
        
        self.train_signal_bindings[button_name] = None
        self.update_train_buttons_colors()

    def update_train_buttons_colors(self):
        for button_name, signal in self.train_signal_bindings.items():
            btn = self.train_buttons.get(button_name)
            if btn and hasattr(btn, 'original_fill'):
                if DraggableMixin.engineer_mode and signal is not None:
                    btn.original_fill = "#3a6a3a"
                else:
                    btn.original_fill = "#4a4a4a"
                
                btn.pressed_fill = "#2a2a2a"
                
                if hasattr(btn, 'oval'):
                    btn.itemconfig(btn.oval, fill=btn.original_fill)

    def show_invite_bind_menu(self, event, button_name):
        if not DraggableMixin.engineer_mode:
            return
        
        menu = tk.Menu(self.root, tearoff=0, bg="#333333", fg="white")
        
        from config import elements
        signals = []
        for element in elements:
            if isinstance(element, (SingleSignal, SingleSignalMirrored, DoubleSignal, DoubleSignalMirrored)):
                signal_name = element.name if element.name else f"Без имени (id:{id(element)})"
                signals.append((element, signal_name))
        
        if not signals:
            menu.add_command(label="Нет светофоров на схеме", state="disabled")
        else:
            if self.invite_signal_bindings.get(button_name) is not None:
                menu.add_command(label="Отвязать", command=lambda: self.unbind_invite_button(button_name))
                menu.add_separator()
            
            for signal, signal_name in signals:
                is_bound = self.invite_signal_bindings.get(button_name) == signal
                label = f"✓ {signal_name}" if is_bound else f"  {signal_name}"
                menu.add_command(label=label, 
                               command=lambda s=signal, bn=button_name: self.bind_invite_button(bn, s))
        
        menu.post(event.x_root, event.y_root)

    def bind_invite_button(self, button_name, signal):
        self.invite_signal_bindings[button_name] = signal
        self.update_invite_buttons_colors()

    def unbind_invite_button(self, button_name):
        self.invite_signal_bindings[button_name] = None
        self.update_invite_buttons_colors()

    def show_bind_shunting_signal_menu(self, button_name):
        if not DraggableMixin.engineer_mode:
            return
        
        menu = tk.Menu(self.root, tearoff=0, bg="#333333", fg="white")
        
        from config import elements
        signals = []
        for element in elements:
            if isinstance(element, (SingleSignal, SingleSignalMirrored, DoubleSignal, DoubleSignalMirrored)):
                signal_name = element.name if element.name else f"Без имени (id:{id(element)})"
                signals.append((element, signal_name))
        
        if not signals:
            menu.add_command(label="Нет светофоров на схеме", state="disabled")
        else:
            if self.shunting_signal_bindings.get(button_name) is not None:
                menu.add_command(
                    label="Отвязать светофор",
                    command=lambda: self.unbind_shunting_button(button_name)
                )
                menu.add_separator()
            
            for signal, signal_name in signals:
                is_bound = self.shunting_signal_bindings.get(button_name) == signal
                label = f"✓ {signal_name}" if is_bound else f"  {signal_name}"
                menu.add_command(
                    label=label,
                    command=lambda s=signal, bn=button_name: self.bind_shunting_button(bn, s)
                )
        
        menu.post(self.root.winfo_pointerx(), self.root.winfo_pointery())

    def bind_shunting_button(self, button_name, signal):
        if not DraggableMixin.engineer_mode:
            return
        
        self.shunting_signal_bindings[button_name] = signal
        print(f"[UI] Привязан маневровый сигнал {button_name} (цвет НЕ изменён, ожидается от сервера)")
        self.update_shunting_buttons_colors()

    def unbind_shunting_button(self, button_name):
        if not DraggableMixin.engineer_mode:
            return
        
        self.shunting_signal_bindings[button_name] = None
        self.update_shunting_buttons_colors()

    def update_shunting_buttons_colors(self):
        for button_name, signal in self.shunting_signal_bindings.items():
            btn = self.shunting_buttons.get(button_name)
            if btn and hasattr(btn, 'original_fill'):
                if DraggableMixin.engineer_mode and signal is not None:
                    btn.original_fill = "#3a6a3a"
                else:
                    btn.original_fill = "#4a4a4a"
                
                btn.pressed_fill = "#2a2a2a"
                
                if hasattr(btn, 'oval'):
                    btn.itemconfig(btn.oval, fill=btn.original_fill)

    def create_engineer_login_button(self):
        self.login_button = tk.Button(
            self.root, 
            text="Режим инженера", 
            command=self.show_engineer_login,
            bg="#555", 
            fg="white",
            font=("Times New Roman", 11, "bold"),
            padx=10,
            pady=5
        )
        self.login_button.place(relx=1.0, x=-10, y=10, anchor="ne")

    def show_engineer_login(self):
        login_dialog = tk.Toplevel(self.root)
        login_dialog.title("Вход в режим инженера")
        login_dialog.geometry("450x300")
        login_dialog.resizable(False, False)
        login_dialog.configure(bg="#333333")
        
        login_dialog.transient(self.root)
        login_dialog.grab_set()
        
        self.root.update_idletasks()
        main_x = self.root.winfo_x()
        main_y = self.root.winfo_y()
        main_width = self.root.winfo_width()
        main_height = self.root.winfo_height()
        
        dialog_width = 450
        dialog_height = 300
        x = main_x + (main_width - dialog_width) // 2
        y = main_y + (main_height - dialog_height) // 2
        login_dialog.geometry(f"{dialog_width}x{dialog_height}+{x}+{y}")
        
        title_label = tk.Label(
            login_dialog, 
            text="Авторизация", 
            font=("Times New Roman", 18, "bold"),
            bg="#333333",
            fg="#CCCCCC"
        )
        title_label.pack(pady=(25, 10))
        
        separator = tk.Frame(login_dialog, height=2, bg="#555555")
        separator.pack(fill="x", padx=40, pady=5)
        
        warning_label = tk.Label(
            login_dialog, 
            text="Для доступа к режиму инженера\nтребуется авторизация",
            font=("Times New Roman", 12),
            bg="#333333",
            fg="#AAAAAA",
            justify="center"
        )
        warning_label.pack(pady=(15, 20))
        
        login_frame = tk.Frame(login_dialog, bg="#333333")
        login_frame.pack(pady=8, padx=50, fill="x")
        
        tk.Label(
            login_frame, 
            text="Логин:", 
            bg="#333333", 
            fg="#CCCCCC",
            font=("Times New Roman", 12),
            width=8,
            anchor="w"
        ).pack(side="left")
        
        login_entry = tk.Entry(
            login_frame, 
            width=25,
            bg="#444444",
            fg="white",
            insertbackground="white",
            relief="flat",
            font=("Times New Roman", 12)
        )
        login_entry.pack(side="right", expand=True, fill="x")
        login_entry.insert(0, "admin")
        
        password_frame = tk.Frame(login_dialog, bg="#333333")
        password_frame.pack(pady=8, padx=50, fill="x")
        
        tk.Label(
            password_frame, 
            text="Пароль:", 
            bg="#333333", 
            fg="#CCCCCC",
            font=("Times New Roman", 12),
            width=8,
            anchor="w"
        ).pack(side="left")
        
        password_entry = tk.Entry(
            password_frame, 
            width=25, 
            show="•",
            bg="#444444",
            fg="white",
            insertbackground="white",
            relief="flat",
            font=("Times New Roman", 12)
        )
        password_entry.pack(side="right", expand=True, fill="x")
        
        separator2 = tk.Frame(login_dialog, height=2, bg="#555555")
        separator2.pack(fill="x", padx=40, pady=(20, 15))
        
        button_frame = tk.Frame(login_dialog, bg="#333333")
        button_frame.pack(pady=10)
        
        def on_login():
            login = login_entry.get()
            password = password_entry.get()
            
            if password == "0000":
                login_dialog.destroy()
                self.activate_engineer_mode()
                
                info_dialog = tk.Toplevel(self.root)
                info_dialog.title("Информация")
                info_dialog.geometry("350x180")
                info_dialog.configure(bg="#333333")
                info_dialog.transient(self.root)
                info_dialog.grab_set()
                
                x = main_x + (main_width - 350) // 2
                y = main_y + (main_height - 180) // 2
                info_dialog.geometry(f"350x180+{x}+{y}")
                
                tk.Label(
                    info_dialog,
                    text=f"Добро пожаловать, {login}!",
                    font=("Times New Roman", 16),
                    bg="#333333",
                    fg="#CCCCCC",
                    pady=25
                ).pack()
                
                tk.Label(
                    info_dialog,
                    text="Режим инженера активирован.",
                    font=("Times New Roman", 12),
                    bg="#333333",
                    fg="#AAAAAA"
                ).pack()
                
                tk.Button(
                    info_dialog,
                    text="OK",
                    command=info_dialog.destroy,
                    bg="#444444",
                    fg="white",
                    relief="flat",
                    width=15,
                    height=2,
                    font=("Times New Roman", 12)
                ).pack(pady=20)
                
                info_dialog.after(2000, info_dialog.destroy)
                
            else:
                error_label = tk.Label(
                    login_dialog,
                    text="Неверный пароль!",
                    font=("Times New Roman", 11),
                    bg="#333333",
                    fg="#FF6666"
                )
                error_label.pack(pady=5)
                error_label.after(2000, error_label.destroy)
                
                password_entry.delete(0, tk.END)
                password_entry.focus()
        
        def on_cancel():
            login_dialog.destroy()
        
        button_container = tk.Frame(login_dialog, bg="#333333")
        button_container.pack(pady=15)
        
        login_btn = tk.Button(
            button_container, 
            text="Войти", 
            command=on_login, 
            bg="#444444", 
            fg="white",
            relief="flat",
            width=15,
            height=2,
            font=("Times New Roman", 12, "bold"),
            activebackground="#555555",
            activeforeground="white"
        )
        login_btn.pack(side="left", padx=15)
        
        cancel_btn = tk.Button(
            button_container, 
            text="Отмена", 
            command=on_cancel, 
            bg="#444444", 
            fg="white",
            relief="flat",
            width=15,
            height=2,
            font=("Times New Roman", 12, "bold"),
            activebackground="#555555",
            activeforeground="white"
        )
        cancel_btn.pack(side="left", padx=15)
        
        password_entry.bind("<Return>", lambda e: on_login())
        login_entry.bind("<Return>", lambda e: password_entry.focus())
        
        password_entry.focus()

    def activate_engineer_mode(self):
        if self.engineer_panel_visible:
            return
        
        self._save_all_elements_original_colors()
        
        self.route_system.reset_all_highlights()
        self.route_system._current_active_routes.clear()
        self.route_system.active_route = None
        self.full_route_system.reset_all_highlights()
        
        DraggableMixin.engineer_mode = True
        self.engineer_panel_visible = True
        
        self.login_button.place_forget()
        
        self.create_ui()
        
        for button_number in self.arrow_states:
            self.update_rect_indicator_color(button_number)
            
            bound_arrow = self.arrow_bindings.get(button_number)
            if bound_arrow is not None:
                if bound_arrow in elements:
                    self.sync_arrow_state_from_element(button_number, bound_arrow)
                else:
                    found = False
                    for elem in elements:
                        if hasattr(elem, 'arrow_type') and hasattr(elem, 'name') and elem.name == button_number:
                            self.arrow_bindings[button_number] = elem
                            self.sync_arrow_state_from_element(button_number, elem)
                            found = True
                            break
                    if not found:
                        self.arrow_bindings[button_number] = None
        
        self.update_train_buttons_colors()
        self.update_invite_buttons_colors()
        self.update_shunting_buttons_colors()
        
        print("Режим инженера активирован")

    def _save_all_elements_original_colors(self):
        from config import elements, sections
        
        for elem in elements:
            if elem.__class__.__name__ == 'PathElement':
                if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                    try:
                        elem._original_fill_color = elem.canvas.itemcget(elem.line_ids[1], "fill")
                    except:
                        elem._original_fill_color = elem.fill_color
            
            if hasattr(elem, 'arrow_type'):
                if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                    try:
                        elem._original_arrow_color = elem.canvas.itemcget(elem.line_ids[1], "fill")
                    except:
                        elem._original_arrow_color = elem.fill_color
                
                if hasattr(elem, 'horizontal_fill_ids') and elem.horizontal_fill_ids:
                    try:
                        elem._original_horizontal_color = elem.canvas.itemcget(elem.horizontal_fill_ids[0], "fill")
                    except:
                        elem._original_horizontal_color = elem.fill_color
                
                if hasattr(elem, 'diagonal_fill_ids') and elem.diagonal_fill_ids:
                    try:
                        elem._original_diagonal_color = elem.canvas.itemcget(elem.diagonal_fill_ids[0], "fill")
                    except:
                        elem._original_diagonal_color = elem.fill_color
            
            if elem.__class__.__name__ == 'StationLabel':
                if hasattr(elem, 'text_id') and elem.text_id:
                    try:
                        elem._original_text_color = elem.canvas.itemcget(elem.text_id, "fill")
                    except:
                        elem._original_text_color = "white"
                if hasattr(elem, 'rect_id') and elem.rect_id:
                    try:
                        elem._original_rect_outline = elem.canvas.itemcget(elem.rect_id, "outline")
                    except:
                        elem._original_rect_outline = "red"
                    try:
                        elem._original_rect_fill = elem.canvas.itemcget(elem.rect_id, "fill")
                    except:
                        elem._original_rect_fill = ""
            
            if elem.__class__.__name__ == 'TextLabel':
                if hasattr(elem, 'text_id') and elem.text_id:
                    try:
                        elem._original_text_color = elem.canvas.itemcget(elem.text_id, "fill")
                    except:
                        elem._original_text_color = elem.text_color
        
        for section in sections:
            if hasattr(section, 'section_text_id') and section.section_text_id:
                try:
                    section._original_text_color = section.canvas.itemcget(section.section_text_id, "fill")
                except:
                    section._original_text_color = "white"

    def create_ui(self):
        self.toolbar_frame = tk.Frame(self.root, bg="#2b2b2b", width=230)
        self.toolbar_frame.pack(side="right", fill="y", padx=0, pady=0, before=self.canvas.master)
        self.toolbar_frame.pack_propagate(False)
        
        self.create_logout_button()
        self.create_collapse_button()
        
        self.canvas_frame = tk.Canvas(
            self.toolbar_frame, 
            bg="#2b2b2b", 
            highlightthickness=0
        )
        self.canvas_frame.pack(side="left", fill="both", expand=True)
        
        self.scrollbar = tk.Scrollbar(
            self.toolbar_frame, 
            orient="vertical", 
            command=self.canvas_frame.yview
        )
        self.scrollbar.pack(side="right", fill="y")
        
        self.canvas_frame.configure(yscrollcommand=self.scrollbar.set)
        
        self.frame = tk.Frame(self.canvas_frame, bg="#2b2b2b")
        self.canvas_frame.create_window((0, 0), window=self.frame, anchor="nw", width=215)
        
        self.frame.bind("<Configure>", lambda e: self.canvas_frame.configure(scrollregion=self.canvas_frame.bbox("all")))
        
        arrow_buttons = [
            ("Стрелка минусовая вниз-вправо", ARMLineDownRight),
            ("Стрелка минусовая вниз-влево", ARMLineDownLeft),
            ("Стрелка минусовая вверх-вправо", ARMLineUpRight),
            ("Стрелка минусовая вверх-влево", ARMLineUpLeft),
            ("Стрелка минусовая вниз-вправо (без линии)", ARMLineDownRightNoLine),
            ("Стрелка минусовая вниз-влево (без линии)", ARMLineDownLeftNoLine),
            ("Стрелка минусовая вверх-вправо (без линии)", ARMLineUpRightNoLine),
            ("Стрелка минусовая вверх-влево (без линии)", ARMLineUpLeftNoLine),
            ("Стрелка плюсовая вверх-влево", ARMUpLineUpLeft),
            ("Стрелка плюсовая вверх-вправо", ARMUpLineUpRight),
            ("Стрелка плюсовая вниз-влево", ARMUpLineDownLeft),
            ("Стрелка плюсовая вниз-вправо", ARMUpLineDownRight),
            ("Копия стрелки плюсовая вверх-влево (Short)", ARMUpLineUpLeftCopy),
            ("Копия стрелки плюсовая вверх-вправо (Short)", ARMUpLineUpRightCopy),
            ("Копия стрелки плюсовая вниз-влево (Short)", ARMUpLineDownLeftCopy),
            ("Копия стрелки плюсовая вниз-вправо (Short)", ARMUpLineDownRightCopy),
        ]
        
        for text, cls in arrow_buttons:
            self.create_button_with_led(text, lambda c=cls: self.add_arrow(c))
        
        self.create_button_with_led("Добавить путь", self.add_path)
        self.create_button_with_led("Одинарный светофор", self.add_single_signal)
        self.create_button_with_led("Двойной светофор", self.add_double_signal)
        self.create_button_with_led("Одинарный зеркальный", self.add_single_signal_mirrored)
        self.create_button_with_led("Двойной зеркальный", self.add_double_signal_mirrored)
        self.create_button_with_led("Станция", self.add_station_label)
        self.create_button_with_led("Тупик", self.add_buffer_stop)
        self.create_button_with_led("Зеркальный тупик", self.add_buffer_stop_mirrored)
        self.create_button_with_led("Текст", self.add_text_label)
        self.create_button_with_led("Часы", self.add_clock_widget)
        
        self.create_button_with_led("В плюс", self.animate_arrow_to_plus)
        self.create_button_with_led("В минус", self.animate_arrow_to_minus)
        
        self.create_button_with_led("Смешанная анимация секции", self.toggle_section_animation)
        self.create_button_with_led("Параллельная анимация секции", self.toggle_parallel_section_animation)
        self.create_button_with_led("Сбросить всё", self.reset_all_blinking)
        
        self.create_button_with_led("Переместить схему", self.toggle_move_schema_mode)
        
        self.create_button_with_led("Создать секцию", self.create_section)
        self.create_button_with_led("Удалить секцию", self.delete_section)
        self.create_button_with_led("Удалить элемент", self.delete_element)
        self.create_button_with_led("Вернуть элемент", self.restore_element)
        
        self.create_button_with_led("Редактор маршрутов", self.start_route_editor_mode)
        self.create_button_with_led("Сохранить маршрут", self.finish_route_creation)
        self.create_button_with_led("Очистить все маршруты", self.clear_all_routes)
        self.create_button_with_led("Удалить текущий маршрут", self.delete_selected_route)

        self.create_button_with_led("Полные маршруты", self.start_full_route_editor_mode)
        self.create_button_with_led("Сохранить полный маршрут", self.finish_full_route_creation)
        self.create_button_with_led("Список полных маршрутов", self.show_full_routes_list)
        self.create_button_with_led("Очистить полные маршруты", self.clear_all_full_routes)
        self.create_button_with_led("Удалить полный маршрут", self.delete_selected_full_route)
        
        self.create_button_with_led("Сохранить схему", lambda: save_schema(self.canvas, self))
        self.create_button_with_led("Загрузить схему", lambda: load_schema(self.canvas, ui_manager=self))
        self.create_button_with_led("Очистить схему", lambda: clear_schema(self.canvas, ui_manager=self))
        
        # НОВЫЕ КНОПКИ ДЛЯ УПРАВЛЕНИЯ СОСТОЯНИЕМ 
        self.create_button_with_led("Сохранить состояние", self.save_state_manually)
        self.create_button_with_led("Восстановить состояние", self.restore_state_manually)
        # КОНЕЦ НОВЫХ КНОПОК 
        
        def on_mousewheel(event):
            self.canvas_frame.yview_scroll(int(-1*(event.delta/120)), "units")
        
        self.canvas_frame.bind("<Enter>", lambda e: self.canvas_frame.bind_all("<MouseWheel>", on_mousewheel))
        self.canvas_frame.bind("<Leave>", lambda e: self.canvas_frame.unbind_all("<MouseWheel>"))

    # НОВЫЕ МЕТОДЫ ДЛЯ РУЧНОГО УПРАВЛЕНИЯ СОСТОЯНИЕМ 
    def save_state_manually(self):
        
        if not DraggableMixin.engineer_mode:
            self.show_notification("Режим инженера для сохранения состояния", "warning")
            return
        self.state_manager.save_state(self)
        self.show_notification("Состояние сохранено", "success")

    def restore_state_manually(self):
       
        if not DraggableMixin.engineer_mode:
            self.show_notification("Режим инженера для восстановления", "warning")
            return
        if self.state_manager.restore_state(self):
            self.show_notification("Состояние восстановлено", "success")
        else:
            self.show_notification("Нет сохранённого состояния", "error")
    # КОНЕЦ НОВЫХ МЕТОДОВ

    def create_button_with_led(self, text, command):
        container = tk.Frame(self.frame, bg="#2b2b2b")
        container.pack(fill="x", pady=2, padx=5)
        
        btn = tk.Button(container, text=text, 
                       command=lambda: self.on_button_click(command, text),
                       bg="#555", fg="white", 
                       font=("Times New Roman", 10),
                       wraplength=160,
                       justify="left",
                       anchor="w",
                       padx=5,
                       pady=3)
        btn.pack(side="left", fill="x", expand=True)
        
        led = tk.Canvas(container, width=14, height=14, bg="#2b2b2b", highlightthickness=0)
        led.pack(side="right", padx=3)
        led_id = led.create_oval(2, 2, 12, 12, fill="#222", outline="#111")
        self.indicators[text] = (led, led_id)
        
        return btn

    def set_led_state(self, name, on):
        if name in self.indicators:
            led, led_id = self.indicators[name]
            led.itemconfig(led_id, fill="lime" if on else "#222")

    def on_button_click(self, command, name):
        if self.active_button and self.active_button != name:
            self.set_led_state(self.active_button, False)
        self.set_led_state(name, True)
        self.active_button = name
        command()

    def create_logout_button(self):
        logout_frame = tk.Frame(self.toolbar_frame, bg="#2b2b2b", height=40)
        logout_frame.pack(side="top", fill="x", pady=(0, 2))
        logout_frame.pack_propagate(False)
        
        self.logout_button = tk.Button(
            logout_frame, 
            text="Выйти из режима", 
            command=self.deactivate_engineer_mode,
            bg="#d32f2f",
            fg="white",
            font=("Times New Roman", 10, "bold"),
            relief="flat",
            padx=5,
            pady=5
        )
        self.logout_button.pack(fill="both", expand=True, padx=5, pady=2)

    def create_collapse_button(self):
        collapse_frame = tk.Frame(self.toolbar_frame, bg="#2b2b2b", height=30)
        collapse_frame.pack(side="top", fill="x", pady=(0, 5))
        collapse_frame.pack_propagate(False)
        
        self.collapse_button = tk.Button(
            collapse_frame,
            text="<< Свернуть панель",
            command=self.toggle_panel,
            bg="#444444",
            fg="white",
            font=("Times New Roman", 9),
            relief="flat",
            padx=5,
            pady=2
        )
        self.collapse_button.pack(fill="x", padx=5, pady=2)

    def toggle_panel(self):
        self.panel_collapsed = not self.panel_collapsed
        
        if self.panel_collapsed:
            new_width = 45
            self.collapse_button.config(text=">>")
            if hasattr(self, 'canvas_frame') and self.canvas_frame:
                self.canvas_frame.pack_forget()
            if hasattr(self, 'scrollbar') and self.scrollbar:
                self.scrollbar.pack_forget()
            if hasattr(self, 'logout_button') and self.logout_button:
                self.logout_button.config(text="Выйти")
        else:
            new_width = 230
            self.collapse_button.config(text="<< Свернуть панель")
            if hasattr(self, 'canvas_frame') and self.canvas_frame:
                self.canvas_frame.pack(side="left", fill="both", expand=True)
            if hasattr(self, 'scrollbar') and self.scrollbar:
                self.scrollbar.pack(side="right", fill="y")
            if hasattr(self, 'logout_button') and self.logout_button:
                self.logout_button.config(text="Выйти из режима")
        
        self.toolbar_frame.config(width=new_width)
        self.toolbar_frame.pack_propagate(False)

    def deactivate_engineer_mode(self):
        if not self.engineer_panel_visible:
            return
        
        if self.move_schema_mode:
            self.toggle_move_schema_mode()
        
        self.route_system.reset_all_highlights()
        self.full_route_system.reset_all_highlights()
        
        self.route_system._current_active_routes.clear()
        self.route_system.active_route = None
        
        for button_name in ["1", "2", "4", "6", "НАП"]:
            if button_name in self.route_buttons:
                btn = self.route_buttons[button_name]
                if hasattr(btn, 'oval'):
                    btn.itemconfig(btn.oval, fill=btn.original_fill)
        
        from config import sections
        
        for section in sections:
            if hasattr(section, 'section_text_id') and section.section_text_id:
                try:
                    section.canvas.itemconfig(section.section_text_id, fill="white")
                except:
                    pass
            
            section.color_state = 0
            section.fill_color = "black"
            
            for element in section.elements:
                element.fill_color = "black"
                element.color_state = 0
                
                if hasattr(element, 'arrow_type'):
                    if hasattr(element, 'minus_animation_active'):
                        element.minus_animation_active = False
                    if hasattr(element, 'plus_animation_active'):
                        element.plus_animation_active = False
                    
                    if hasattr(element, 'redraw'):
                        old_name = element.name
                        old_show_name = element.show_name
                        old_text_x = getattr(element, 'text_x', None)
                        old_text_y = getattr(element, 'text_y', None)
                        old_hide_line = getattr(element, 'hide_line', False)
                        
                        element.redraw()
                        
                        element.name = old_name
                        element.show_name = old_show_name
                        element.text_x = old_text_x
                        element.text_y = old_text_y
                        element.hide_line = old_hide_line
                        element.fill_color = "black"
                        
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
                        
                        if element.show_name and element.name:
                            if hasattr(element, '_update_name_only'):
                                element._update_name_only()
                else:
                    if hasattr(element, 'redraw'):
                        old_fill = element.fill_color
                        if hasattr(element, 'fill_color'):
                            element.fill_color = "black"
                        element.redraw()
                        if hasattr(element, 'fill_color'):
                            element.fill_color = old_fill
        
        from config import elements
        
        for elem in elements:
            if elem.__class__.__name__ == 'PathElement':
                if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                    try:
                        elem.canvas.itemconfig(elem.line_ids[1], fill="black")
                    except:
                        pass
                if hasattr(elem, 'text_id') and elem.text_id:
                    try:
                        elem.canvas.itemconfig(elem.text_id, fill="white")
                    except:
                        pass
                elem.fill_color = "black"
                elem.color_state = 0
            
            if hasattr(elem, 'arrow_type'):
                is_no_control = False
                for btn, arrow_data in self.arrow_states.items():
                    if arrow_data.get("state") == "no_control" and self.arrow_bindings.get(btn) == elem:
                        is_no_control = True
                        break
                
                if not is_no_control:
                    elem.fill_color = "black"
                    elem.color_state = 0
                    
                    if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                        try:
                            elem.canvas.itemconfig(elem.line_ids[1], fill="black")
                        except:
                            pass
                    
                    if hasattr(elem, 'horizontal_fill_ids'):
                        for fill_id in elem.horizontal_fill_ids:
                            try:
                                elem.canvas.itemconfig(fill_id, fill="black")
                            except:
                                pass
                    
                    if hasattr(elem, 'diagonal_fill_ids'):
                        for fill_id in elem.diagonal_fill_ids:
                            try:
                                elem.canvas.itemconfig(fill_id, fill="black")
                            except:
                                pass
            
            if elem.__class__.__name__ == 'StationLabel':
                if hasattr(elem, 'text_id') and elem.text_id:
                    try:
                        elem.canvas.itemconfig(elem.text_id, fill="white")
                    except:
                        pass
                if hasattr(elem, 'rect_id') and elem.rect_id:
                    try:
                        elem.canvas.itemconfig(elem.rect_id, outline="red", fill="")
                    except:
                        pass
            
            if elem.__class__.__name__ == 'TextLabel':
                if hasattr(elem, 'text_id') and elem.text_id:
                    try:
                        elem.canvas.itemconfig(elem.text_id, fill=elem.text_color)
                    except:
                        pass
        
        DraggableMixin.engineer_mode = False
        self.engineer_panel_visible = False
        
        if hasattr(self, 'toolbar_frame') and self.toolbar_frame:
            self.toolbar_frame.destroy()
            self.toolbar_frame = None
        
        self.canvas_frame = None
        self.scrollbar = None
        self.frame = None
        self.panel_collapsed = False
        
        self.create_engineer_login_button()
        
        DraggableMixin.selected_element = None
        
        self.update_train_buttons_colors()
        self.update_invite_buttons_colors()
        self.update_shunting_buttons_colors()
        
        for button_number in self.arrow_states:
            if self.arrow_states[button_number].get("state") == "no_control":
                rect_indicator = self.arrow_states[button_number]["rect_indicator"]
                if hasattr(rect_indicator, 'rect'):
                    rect_indicator.itemconfig(rect_indicator.rect, fill="#8B0000", outline="#FF0000")
                self.clear_indicator_state(button_number)
            else:
                self.update_rect_indicator_color(button_number)
        
        print("Режим инженера деактивирован")

    def create_arrows_top_block(self, parent):
        
        btn_frame = tk.Frame(parent, bg="#2d2d2d")
        btn_frame.pack(expand=True, pady=5)
        
        small_size = 24
        big_size = 38
        rect_width = 42
        rect_height = 12
        
        arrow_sets = [
            ("1", "+", "-"),
            ("2", "+", "-"),
            ("4", "+", "-"),
            ("6", "+", "-"),
        ]
        
        for big_text, left_text, right_text in arrow_sets:
            pair_frame = tk.Frame(btn_frame, bg="#2d2d2d")
            pair_frame.pack(side="left", padx=8, pady=5)
            
            # Верхний ряд - прямоугольный индикатор
            rect_row = tk.Frame(pair_frame, bg="#2d2d2d")
            rect_row.pack(pady=(0, 5))
            
            rect_indicator = self.create_rect_indicator(rect_row, big_text, width=rect_width, height=rect_height)
            self.top_arrows_rect[big_text] = rect_indicator
            
            # Средний ряд - круглые индикаторы + и -
            middle_row = tk.Frame(pair_frame, bg="#2d2d2d")
            middle_row.pack()
            
            left_indicator = self.create_circle_indicator(middle_row, left_text, size=small_size)
            self.top_arrows_small_left[big_text] = left_indicator
            
            right_indicator = self.create_circle_indicator(middle_row, right_text, size=small_size)
            self.top_arrows_small_right[big_text] = right_indicator
            
            # Нижний ряд - большая кнопка
            bottom_row = tk.Frame(pair_frame, bg="#2d2d2d")
            bottom_row.pack(pady=(5, 0))
            
            big_btn = self.create_clickable_round_button(bottom_row, big_text, size=big_size)
            self.top_arrows_big[big_text] = big_btn
            
            if hasattr(big_btn, 'oval'):
                big_btn.tag_bind(big_btn.oval, "<Button-1>", 
                               lambda e, num=big_text: self.show_arrow_context_menu(e, num))
                big_btn.tag_bind(big_btn.oval, "<Button-1>", 
                               lambda e, num=big_text: self.on_arrow_click_for_route(num), add=True)
            if hasattr(big_btn, 'text_label') and big_btn.text_label:
                big_btn.text_label.bind("<Button-1>", 
                                       lambda e, num=big_text: self.show_arrow_context_menu(e, num))
                big_btn.text_label.bind("<Button-1>", 
                                       lambda e, num=big_text: self.on_arrow_click_for_route(num), add=True)
            
            if hasattr(rect_indicator, 'rect'):
                rect_indicator.tag_bind(rect_indicator.rect, "<ButtonPress-3>", 
                                       lambda e, num=big_text: self.show_arrow_bind_menu(e, num))
            
            # Инициализируем состояние стрелки
            self.arrow_states[big_text] = {
                "state": None,
                "rect_indicator": rect_indicator,
                "plus_indicator": left_indicator,
                "minus_indicator": right_indicator,
                "animation_id": None,
                "real_state": None,
                "original_state": None,
                "original_arrow_type": None,
                "original_class": None,
                "original_is_inverted": None,
                "indicator_enabled": True,
                "saved_real_state": None,
                "_entering_no_control": False,
                "controls_disabled": False,
                "command_pending": False
            }

    def create_arrows_bottom_block(self, parent):
        btn_frame = tk.Frame(parent, bg="#2d2d2d")
        btn_frame.pack(expand=True, pady=5)
        
        center_frame = tk.Frame(btn_frame, bg="#2d2d2d")
        center_frame.pack(expand=True)
        
        self.bottom_arrows = {}
        self.bottom_arrow_mapping = {
            "1ВК": "1",
            "2ВК": "2",
            "4ВК": "4",
            "6ВК": "6"
        }
        
        for text in ["1ВК", "2ВК", "4ВК", "6ВК"]:
            btn = self.create_round_button(
                center_frame, 
                text, 
                command=lambda t=text: self.on_bottom_arrow_click(t),
                size=38
            )
            self.bottom_arrows[text] = btn

    def on_bottom_arrow_click(self, button_text: str):

        arrow_number = self.bottom_arrow_mapping.get(button_text)
        if not arrow_number:
            return
        
        # Проверяем только "Нет контроля" (NoControl) — это особое состояние
        if arrow_number in self.arrow_states:
            if self.arrow_states[arrow_number].get("state") == "no_control":
                self.show_notification(f"Стрелка {arrow_number}ВК в состоянии 'Нет контроля'", "error")
                return
            
            if self.arrow_states[arrow_number].get("controls_disabled", False):
                self.show_notification(f"Стрелка {arrow_number}ВК в состоянии 'Нет контроля'", "warning")
                return
        
        btn = self.bottom_arrows.get(button_text)
        if btn:
            x = btn.winfo_rootx()
            y = btn.winfo_rooty() + btn.winfo_height()
            self._last_button_coords = (x, y)
        else:
            self._last_button_coords = None
        
        # Всегда показываем диалог подтверждения
        self.show_route_occupation_dialog(arrow_number)
        
    def show_route_occupation_dialog(self, arrow_number: str):

        display_name = f"{arrow_number}ВК"
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Подтверждение перевода стрелки")
        dialog.geometry("500x220")
        dialog.configure(bg="#2d2d2d")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 500) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 220) // 2
        dialog.geometry(f"+{x}+{y}")
        
        border_frame = tk.Frame(dialog, bg="#555555", highlightbackground="#888888", highlightcolor="#888888", highlightthickness=1)
        border_frame.pack(fill="both", expand=True, padx=2, pady=2)
        
        main_frame = tk.Frame(border_frame, bg="#2d2d2d")
        main_frame.pack(fill="both", expand=True, padx=20, pady=15)
        
        warning_label = tk.Label(
            main_frame,
            text="⚠️",
            font=("Arial", 38),
            bg="#2d2d2d",
            fg="#FFA500"
        )
        warning_label.pack(pady=(5, 5))
        
        message_label = tk.Label(
            main_frame,
            text=f"Вы действительно хотите перевести стрелку {display_name},\nсекция которой занята в маршруте?",
            font=("Times New Roman", 13),
            bg="#2d2d2d",
            fg="#ffffff",
            justify="center"
        )
        message_label.pack(pady=(5, 15))
        
        button_frame = tk.Frame(main_frame, bg="#2d2d2d")
        button_frame.pack(pady=5)
        
        def on_yes():
            dialog.destroy()
            # Проверяем, есть ли активный маршрут
            if self.lock_manager.active_route_id is not None:
                # Сбрасываем маршрут и переводим стрелку
                self.force_reset_route_and_translate_switch(arrow_number)
            else:
                # Просто показываем меню перевода стрелки
                self.show_arrow_context_menu_for_bottom(arrow_number)
        
        def on_no():
            dialog.destroy()
            self.show_notification(f"Перевод стрелки {display_name} отменён", "info")
        
        yes_btn = tk.Button(
            button_frame,
            text="Да",
            command=on_yes,
            bg="#4CAF50",
            fg="white",
            font=("Times New Roman", 11, "bold"),
            padx=30,
            pady=6,
            relief="flat",
            cursor="hand2",
            activebackground="#45a049"
        )
        yes_btn.pack(side="left", padx=15)
        
        no_btn = tk.Button(
            button_frame,
            text="Нет",
            command=on_no,
            bg="#f44336",
            fg="white",
            font=("Times New Roman", 11, "bold"),
            padx=30,
            pady=6,
            relief="flat",
            cursor="hand2",
            activebackground="#d32f2f"
        )
        no_btn.pack(side="left", padx=15)
        
        dialog.bind("<Return>", lambda e: on_yes())
        dialog.bind("<Escape>", lambda e: on_no())
        
    def force_reset_route_and_translate_switch(self, arrow_number: str):

        # Получаем активный route_id из менеджера блокировок
        active_route_id = self.lock_manager.active_route_id

        # Сначала деактивируем через full_route_system — он хранит правильные
        # ссылки на объекты FullRoute с заполненными _saved_colors и paths.
        # Это единственный надёжный способ снять подсветку путей.
        if hasattr(self, 'full_route_system'):
            if active_route_id:
                # Пытаемся деактивировать по ID (снимает подсветку + кнопку)
                deactivated = self.full_route_system.deactivate_by_route_id(active_route_id)
                if not deactivated:
                    # Fallback: деактивируем все активные маршруты
                    self.full_route_system.deactivate_all()
            else:
                self.full_route_system.deactivate_all()

            # Дополнительная страховка: принудительно красим все пути в чёрный
            from config import elements as _elements
            for elem in _elements:
                if elem.__class__.__name__ == 'PathElement':
                    if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                        try:
                            elem.canvas.itemconfig(elem.line_ids[1], fill='black')
                        except Exception:
                            pass

        # Снимаем блокировку (если full_route_system.deactivate не снял её сам)
        if self.lock_manager.active_route_id is not None:
            self.lock_manager.deactivate_current()

        self.show_notification(f"Маршрут сброшен, перевод стрелки {arrow_number}...", "info")

        # Показываем меню выбора положения
        self.show_arrow_context_menu_for_bottom(arrow_number)

    def show_arrow_context_menu_for_bottom(self, arrow_number: str):

        display_name = f"{arrow_number}ВК"
        
        menu = tk.Menu(self.root, tearoff=0, bg="#333333", fg="white")
        
        menu.add_command(
            label=f"Перевести в плюс +",
            command=lambda: self.set_arrow_state_from_bottom(arrow_number, "plus")
        )
        menu.add_command(
            label=f"Перевести в минус -",
            command=lambda: self.set_arrow_state_from_bottom(arrow_number, "minus")
        )
        menu.add_separator()
        
        bound_arrow = self.arrow_bindings.get(arrow_number)
        if bound_arrow is not None:
            current_state = self.arrow_states[arrow_number].get("state")
            if current_state == "no_control":
                menu.add_command(
                    label="Выйти из нет контроля",
                    command=lambda: self.exit_no_control(arrow_number)
                )
            else:
                menu.add_command(
                    label="Нет контроля",
                    command=lambda: self.set_arrow_state_no_control(arrow_number)
                )
        else:
            menu.add_command(label="Стрелка не привязана", state="disabled")
        
        try:
            if hasattr(self, '_last_button_coords') and self._last_button_coords:
                x, y = self._last_button_coords
                menu.post(x, y)
            else:
                menu.post(self.root.winfo_pointerx(), self.root.winfo_pointery())
        except Exception as e:
            print(f"Ошибка показа меню: {e}")

    def set_arrow_state_from_bottom(self, arrow_number: str, state: str):

        # Проверяем блокировку через менеджер (но она уже должна быть снята)
        can_translate, reason = self.lock_manager.can_translate_switch(arrow_number)
        if not can_translate:
            self.show_notification(f"{reason}", "error")
            return
        
        if arrow_number in self.arrow_states:
            if self.arrow_states[arrow_number].get("command_pending", False):
                self.show_notification(f"Команда для стрелки {arrow_number} уже выполняется...", "warning")
                return
            
            if self.arrow_states[arrow_number].get("controls_disabled", False):
                self.show_notification(f"Стрелка {arrow_number} в состоянии 'Нет контроля'", "warning")
                return
            
            if self.arrow_states[arrow_number].get("state") == "no_control":
                self.show_notification(f"Стрелка {arrow_number} в состоянии 'Нет контроля'", "error")
                return
        
        device = self.device_mapping.get(arrow_number)
        if device:
            method = "MoveToPlus" if state == "plus" else "MoveToMinus"
            self.arrow_states[arrow_number]["command_pending"] = True
            
            self.show_notification(f"Перевод стрелки {arrow_number} в {state}...", "info")
            
            success = self.call_method_on_device(device, method)
            
            def clear_pending():
                if arrow_number in self.arrow_states:
                    self.arrow_states[arrow_number]["command_pending"] = False
            self.root.after(2000, clear_pending)

    def is_arrow_occupied_in_route(self, arrow_number: str) -> bool:
        from route_system import RouteStatus
        
        for route in self.route_system.rules:
            if route.arrow_number == arrow_number and route.status == RouteStatus.ACTIVE:
                return True
        
        if hasattr(self, 'full_route_system'):
            if self.full_route_system.is_arrow_in_active_full_route(arrow_number):
                return True
        
        return False

    def add_arrow(self, eclass):
        x, y = next_arrow_pos["x"], next_arrow_pos["y"]
        name = simpledialog.askstring("Название стрелки", "Введите название стрелки:\n(оставьте пустым, чтобы не показывать имя)", parent=self.root, initialvalue="")
        if name is None:
            name = ""
        e = eclass(self.canvas, x, y, name=name if name else "", show_name=bool(name))
        elements.append(e)
        next_arrow_pos["x"] += GRID_SPACING
        if next_arrow_pos["x"] > 600:
            next_arrow_pos["x"] = 200
            next_arrow_pos["y"] += GRID_SPACING
        if next_arrow_pos["y"] > 500:
            next_arrow_pos["x"] = 200
            next_arrow_pos["y"] = 200

    def add_single_signal(self):
        from config import next_signal_pos
        x, y = next_signal_pos["x"], next_signal_pos["y"]
        name = simpledialog.askstring("Название светофора", "Введите название светофора (Н, Ч1, Ч2, М1, М2 и т.д.):\n(оставьте пустым, чтобы не показывать имя)", parent=self.root, initialvalue="")
        if name is None:
            return
        
        e = SingleSignal(self.canvas, x, y, name=name if name else "", show_name=bool(name), color="black")
        elements.append(e)
        next_signal_pos["x"] += 100
        if next_signal_pos["x"] > 1200:
            next_signal_pos["x"] = 1000
            next_signal_pos["y"] += 80
        if next_signal_pos["y"] > 600:
            next_signal_pos["x"] = 1000
            next_signal_pos["y"] = 200
        
        print(f"[UI] Создан сигнал {name} в режиме ожидания (цвет от сервера)")

    def add_double_signal(self):
        from config import next_signal_pos
        x, y = next_signal_pos["x"], next_signal_pos["y"]
        name = simpledialog.askstring("Название светофора", "Введите название светофора (Н, Ч1, Ч2, М1, М2 и т.д.):\n(оставьте пустым, чтобы не показывать имя)", parent=self.root, initialvalue="")
        if name is None:
            return
        
        e = DoubleSignal(self.canvas, x, y, name=name if name else "", show_name=bool(name), color="red")
        elements.append(e)
        next_signal_pos["x"] += 100
        if next_signal_pos["x"] > 1200:
            next_signal_pos["x"] = 1000
            next_signal_pos["y"] += 80
        if next_signal_pos["y"] > 600:
            next_signal_pos["x"] = 1000
            next_signal_pos["y"] = 200
        
        print(f"[UI] Создан двойной сигнал {name} в режиме ожидания (цвет от сервера)")

    def add_single_signal_mirrored(self):
        from config import next_signal_pos
        x, y = next_signal_pos["x"], next_signal_pos["y"]
        name = simpledialog.askstring("Название светофора", "Введите название светофора (Н, Ч1, Ч2, М1, М2 и т.д.):\n(оставьте пустым, чтобы не показывать имя)", parent=self.root, initialvalue="")
        if name is None:
            return
        
        e = SingleSignalMirrored(self.canvas, x, y, name=name if name else "", show_name=bool(name), color="black")
        elements.append(e)
        next_signal_pos["x"] += 100
        if next_signal_pos["x"] > 1200:
            next_signal_pos["x"] = 1000
            next_signal_pos["y"] += 80
        if next_signal_pos["y"] > 600:
            next_signal_pos["x"] = 1000
            next_signal_pos["y"] = 200
        
        print(f"[UI] Создан зеркальный сигнал {name} в режиме ожидания (цвет от сервера)")

    def add_double_signal_mirrored(self):
        from config import next_signal_pos
        x, y = next_signal_pos["x"], next_signal_pos["y"]
        name = simpledialog.askstring("Название светофора", "Введите название светофора (Н, Ч1, Ч2, М1, М2 и т.д.):\n(оставьте пустым, чтобы не показывать имя)", parent=self.root, initialvalue="")
        if name is None:
            return
        
        e = DoubleSignalMirrored(self.canvas, x, y, name=name if name else "", show_name=bool(name), color="red")
        elements.append(e)
        next_signal_pos["x"] += 100
        if next_signal_pos["x"] > 1200:
            next_signal_pos["x"] = 1000
            next_signal_pos["y"] += 80
        if next_signal_pos["y"] > 600:
            next_signal_pos["x"] = 1000
            next_signal_pos["y"] = 200
        
        print(f"[UI] Создан зеркальный двойной сигнал {name} в режиме ожидания (цвет от сервера)")

    def add_station_label(self):
        from config import next_station_pos
        x, y = next_station_pos["x"], next_station_pos["y"]
        name = simpledialog.askstring("Название станции", "Введите название станции:", initialvalue="Станция")
        if name is None:
            return
        if not name.strip():
            name = "СТАНЦИЯ"
        e = StationLabel(self.canvas, x, y, text=name.strip())
        elements.append(e)
        next_station_pos["y"] += 100
        if next_station_pos["y"] > 600:
            next_station_pos["y"] = 300
            next_station_pos["x"] += 200
        if next_station_pos["x"] > 1000:
            next_station_pos["x"] = 500
            next_station_pos["y"] = 300

    def add_buffer_stop(self):
        from config import next_buffer_pos        
        x, y = next_buffer_pos["x"], next_buffer_pos["y"]
        self.root.lift()
        self.root.focus_force()
        length = simpledialog.askinteger("Длина тупика", "Введите длину тупика (150–800):", parent=self.root, initialvalue=150, minvalue=150, maxvalue=800)
        if length is None:
            return
        name = simpledialog.askstring("Название тупика", "Введите название тупика:\n(оставьте пустым, чтобы скрыть название)", parent=self.root, initialvalue=f"Тупик {len(elements) + 1}")
        if name is None:
            name = f"Тупик {len(elements) + 1}"
        e = BufferStop(self.canvas, x, y, direction="left", length=length, name=name if name else "", show_name=bool(name))
        elements.append(e)
        next_buffer_pos["y"] += 100
        if next_buffer_pos["y"] > 600:
            next_buffer_pos["y"] = 400
            next_buffer_pos["x"] += 200
        if next_buffer_pos["x"] > 1000:
            next_buffer_pos["x"] = 700
            next_buffer_pos["y"] = 400

    def add_buffer_stop_mirrored(self):
        from config import next_buffer_pos
        x, y = next_buffer_pos["x"], next_buffer_pos["y"]
        self.root.lift()
        self.root.focus_force()
        length = simpledialog.askinteger("Длина тупика", "Введите длину тупика (150–800):", parent=self.root, initialvalue=150, minvalue=150, maxvalue=800)
        if length is None:
            return
        name = simpledialog.askstring("Название тупика", "Введите название тупика:\n(оставьте пустым, чтобы скрыть название)", parent=self.root, initialvalue=f"Тупик {len(elements) + 1}")
        if name is None:
            name = f"Тупик {len(elements) + 1}"
        e = BufferStopMirrored(self.canvas, x, y, length=length, name=name if name else "", show_name=bool(name))
        elements.append(e)
        next_buffer_pos["y"] += 100
        if next_buffer_pos["y"] > 600:
            next_buffer_pos["y"] = 400
            next_buffer_pos["x"] += 200
        if next_buffer_pos["x"] > 1000:
            next_buffer_pos["x"] = 700
            next_buffer_pos["y"] = 400

    def add_text_label(self):
        x, y = next_text_pos["x"], next_text_pos["y"]
        self.root.lift()
        self.root.focus_force()
        text = simpledialog.askstring("Текст", "Введите текст:", parent=self.root, initialvalue="Текст")
        if text is None or not text.strip():
            return
        e = TextLabel(self.canvas, x, y, text=text.strip())
        elements.append(e)
        next_text_pos["y"] += 40
        if next_text_pos["y"] > 600:
            next_text_pos["y"] = 200
            next_text_pos["x"] += 100
        if next_text_pos["x"] > 1000:
            next_text_pos["x"] = 600
            next_text_pos["y"] = 200

    def add_clock_widget(self):
        x, y = next_text_pos["x"], next_text_pos["y"]
        e = ClockWidget(self.canvas, x, y)
        elements.append(e)
        next_text_pos["y"] += 60
        if next_text_pos["y"] > 600:
            next_text_pos["y"] = 200
            next_text_pos["x"] += 120
        if next_text_pos["x"] > 1000:
            next_text_pos["x"] = 600
            next_text_pos["y"] = 200

    def add_path(self):
        from config import next_path_pos
        x, y = next_path_pos["x"], next_path_pos["y"]
        self.root.lift()
        self.root.focus_force()
        length = simpledialog.askinteger("Длина пути", "Введите длину пути (150–800):", parent=self.root, initialvalue=150, minvalue=150, maxvalue=800)
        if length is None:
            return
        name = simpledialog.askstring("Название пути", "Введите название пути:\n(оставьте пустым, чтобы скрыть название)", parent=self.root, initialvalue=f"Путь {len(elements) + 1}")
        if name is None:
            name = f"Путь {len(elements) + 1}"
        e = PathElement(self.canvas, x, y, length=length, name=name if name else "", show_name=bool(name))
        elements.append(e)
        next_path_pos["y"] += 80
        if next_path_pos["y"] > 600:
            next_path_pos["y"] = 500
            next_path_pos["x"] += 300
        if next_path_pos["x"] > 1000:
            next_path_pos["x"] = 800
            next_path_pos["y"] = 500

    def animate_arrow_to_plus(self):
        if not DraggableMixin.selected_element:
            print("Сначала выберите стрелку")
            return
        selected = DraggableMixin.selected_element
        if not hasattr(selected, 'arrow_type') or selected.arrow_type != "plus":
            return
        if selected in active_animations:
            stop_animation_for_arrow(selected)
        else:
            from animation import start_plus_animation_for_arrow
            start_plus_animation_for_arrow(selected)

    def animate_arrow_to_minus(self):
        if not DraggableMixin.selected_element:
            print("Сначала выберите стрелку")
            return
        selected = DraggableMixin.selected_element
        if not hasattr(selected, 'arrow_type') or selected.arrow_type != "minus":
            return
        if selected in active_animations:
            stop_animation_for_arrow(selected)
        else:
            from animation import start_minus_animation_for_arrow
            start_minus_animation_for_arrow(selected)

    def toggle_section_animation(self):
        if not DraggableMixin.selected_element:
            print("Сначала выберите секцию")
            return
        selected = DraggableMixin.selected_element
        if not isinstance(selected, Section):
            return
        if selected.animation_active:
            selected.stop_animation_for_section()
            self.set_led_state("Смешанная анимация секции", False)
        else:
            selected.start_mixed_animation_for_section()
            self.set_led_state("Смешанная анимация секции", True)

    def toggle_parallel_section_animation(self):
        if not DraggableMixin.selected_element:
            print("Сначала выберите секцию")
            return
        selected = DraggableMixin.selected_element
        if not isinstance(selected, Section):
            return
        if selected.animation_active:
            selected.stop_animation_for_section()
            self.set_led_state("Параллельная анимация секции", False)
        else:
            selected.start_parallel_animation_for_section()
            self.set_led_state("Параллельная анимация секции", True)

    def reset_all_blinking(self):
        for arrow, animation_id in list(active_animations.items()):
            if root:
                try:
                    root.after_cancel(animation_id)
                except:
                    pass
            if arrow in elements:
                arrow.minus_animation_active = False
                arrow.plus_animation_active = False
                arrow.minus_animation_id = None
                arrow.plus_animation_id = None
        active_animations.clear()
        for element in elements:
            if hasattr(element, 'stop_blinking'):
                element.stop_blinking()
        for section in sections:
            section.stop_animation_for_section()
        self.set_led_state("Смешанная анимация секции", False)
        self.set_led_state("Параллельная анимация секции", False)

    def toggle_move_schema_mode(self):
        if not DraggableMixin.engineer_mode:
            print("Сначала войдите в режим инженера")
            return
        self.move_schema_mode = not self.move_schema_mode
        self.set_led_state("Переместить схему", self.move_schema_mode)
        if self.move_schema_mode:
            self.canvas.config(cursor="fleur")
            self.canvas.bind("<ButtonPress-3>", self.on_schema_drag_start)
            self.canvas.bind("<B3-Motion>", self.on_schema_drag_motion)
            self.canvas.bind("<ButtonRelease-3>", self.on_schema_drag_stop)
        else:
            self.canvas.config(cursor="")
            self.canvas.unbind("<ButtonPress-3>")
            self.canvas.unbind("<B3-Motion>")
            self.canvas.unbind("<ButtonRelease-3>")

    def on_schema_drag_start(self, event):
        if not self.move_schema_mode:
            return
        self.schema_drag_data["x"] = event.x
        self.schema_drag_data["y"] = event.y
        self.schema_drag_data["active"] = True

    def on_schema_drag_motion(self, event):
        if not self.move_schema_mode or not self.schema_drag_data["active"]:
            return
        dx = event.x - self.schema_drag_data["x"]
        dy = event.y - self.schema_drag_data["y"]
        for element in elements:
            element.move_by(dx, dy)
        for section in sections:
            if section.section_text_id:
                try:
                    self.canvas.move(section.section_text_id, dx, dy)
                except:
                    pass
        self.schema_drag_data["x"] = event.x
        self.schema_drag_data["y"] = event.y

    def on_schema_drag_stop(self, event):
        self.schema_drag_data["active"] = False

    def create_section(self):
        if not DraggableMixin.engineer_mode:
            return
        self.section_creation_mode = not self.section_creation_mode
        self.set_led_state("Создать секцию", self.section_creation_mode)
        if self.section_creation_mode:
            self.selected_for_section = []
            print("Режим создания секции: выбирайте элементы кликом")
        else:
            if len(self.selected_for_section) >= 2:
                valid_elements = [e for e in self.selected_for_section if e.section is None]
                if len(valid_elements) >= 2:
                    name = simpledialog.askstring("Название секции", "Введите название секции:")
                    if name:
                        section = Section(self.canvas, name, valid_elements)
                        sections.append(section)
                        print(f"Создана секция '{name}' с {len(valid_elements)} элементами")
            self.selected_for_section = []

    def delete_section(self):
        if not DraggableMixin.engineer_mode:
            return
        if isinstance(DraggableMixin.selected_element, Section):
            section = DraggableMixin.selected_element
            if section in sections:
                sections.remove(section)
                section.delete()
                section.unbind_elements_from_section()
                DraggableMixin.selected_element = None

    def delete_element(self):
        if not DraggableMixin.engineer_mode or not DraggableMixin.selected_element:
            return
        if isinstance(DraggableMixin.selected_element, Section):
            self.delete_section()
            return
        elem = DraggableMixin.selected_element
        if elem in elements:
            if elem.section:
                print("Нельзя удалить элемент из секции")
                return
            if elem in active_animations:
                stop_animation_for_arrow(elem)
            elements.remove(elem)
            deleted_elements.append(elem)
            elem.delete()
            DraggableMixin.selected_element = None

    def restore_element(self):
        if not deleted_elements:
            return
        elem = deleted_elements.pop()
        elements.append(elem)
        elem.redraw()

    def start_route_editor_mode(self):
        if not DraggableMixin.engineer_mode:
            print("Сначала войдите в режим инженера")
            return
        
        self.route_editor_mode = not getattr(self, 'route_editor_mode', False)
        self.set_led_state("Редактор маршрутов", self.route_editor_mode)
        
        if self.route_editor_mode:
            self.selected_paths_for_route = []
            self.selected_section_for_route = None
            self.selected_arrow_for_route = None
            self.selected_end_button = None
            self.selected_position = None
            print("\nРЕЖИМ СОЗДАНИЯ МАРШРУТА:")
            print("1. (ОПЦИОНАЛЬНО) Кликайте на ПУТИ - добавляются в маршрут")
            print("2. Нажмите на СЕКЦИЮ (текст) - выбор секции (ОБЯЗАТЕЛЬНО)")
            print("3. Нажмите на СТРЕЛКУ внутри выбранной секции (ОБЯЗАТЕЛЬНО)")
            print("4. Нажмите на кнопку маршрута (1,2,4,6,НАП) (ОБЯЗАТЕЛЬНО)")
            print("5. Выберите положение (ПЛЮС или МИНУС) (ОБЯЗАТЕЛЬНО)")
            print("6. Нажмите 'Сохранить маршрут' для завершения")
            
            self.highlight_paths_for_addition()
            self.highlight_sections_for_selection()
        else:
            self.clear_all_paths_highlight()
            self.clear_all_sections_highlight()
            self.selected_paths_for_route = []
            self.selected_section_for_route = None
            self.selected_arrow_for_route = None
            self.selected_end_button = None
            self.selected_position = None
            print("Режим редактора маршрутов выключен")

    def highlight_paths_for_addition(self, color="#00FFAA"):
        from config import elements
        fr_mode = getattr(self, 'full_route_editor_mode', False)
        selected_list = self.fr_selected_paths if fr_mode else self.selected_paths_for_route
        for elem in elements:
            if elem.__class__.__name__ == 'PathElement':
                if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                    try:
                        if elem not in selected_list:
                            if not hasattr(elem, '_saved_color'):
                                elem._saved_color = elem.fill_color
                            elem.canvas.itemconfig(elem.line_ids[1], fill=color)
                        if fr_mode:
                            for line_id in elem.line_ids:
                                elem.canvas.tag_bind(
                                    line_id, "<ButtonPress-3>",
                                    lambda e, el=elem: self._fr_path_right_click(e, el))
                    except:
                        pass

    def highlight_sections_for_selection(self, color="#00AA00"):
        from config import sections
        for section in sections:
            if hasattr(section, 'section_text_id') and section.section_text_id:
                try:
                    if section != self.selected_section_for_route:
                        section.canvas.itemconfig(section.section_text_id, fill=color)
                except:
                    pass

    def clear_all_paths_highlight(self):
        from config import elements
        for elem in elements:
            if elem.__class__.__name__ == 'PathElement':
                if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                    original_color = getattr(elem, '_saved_color', elem.fill_color)
                    try:
                        elem.canvas.itemconfig(elem.line_ids[1], fill=original_color)
                    except:
                        pass
                    for line_id in elem.line_ids:
                        try:
                            elem.canvas.tag_unbind(line_id, "<ButtonPress-3>")
                        except:
                            pass
                if hasattr(elem, 'text_id') and elem.text_id:
                    try:
                        elem.canvas.itemconfig(elem.text_id, fill="white")
                    except:
                        pass

    def clear_all_sections_highlight(self):
        from config import sections
        for section in sections:
            if hasattr(section, 'section_text_id') and section.section_text_id:
                try:
                    section.canvas.itemconfig(section.section_text_id, fill="white")
                except:
                    pass
            for element in section.elements:
                if hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                    original_color = getattr(element, '_saved_section_color', element.fill_color)
                    try:
                        element.canvas.itemconfig(element.line_ids[1], fill=original_color)
                    except:
                        pass

    def on_path_click_in_editor(self, event):
        if not self.route_editor_mode and not getattr(self, 'full_route_editor_mode', False):
            return
        
        from config import elements
        
        clicked_path = None
        for elem in elements:
            if elem.__class__.__name__ == 'PathElement':
                for line_id in elem.line_ids:
                    bbox = self.canvas.bbox(line_id)
                    if bbox and (bbox[0] <= event.x <= bbox[2] and bbox[1] <= event.y <= bbox[3]):
                        clicked_path = elem
                        break
                if clicked_path:
                    break
        
        if not clicked_path:
            return

        if getattr(self, 'full_route_editor_mode', False):
            path_list = self.fr_selected_paths
        else:
            path_list = self.selected_paths_for_route
        
        if clicked_path in path_list:
            path_list.remove(clicked_path)
            original_color = getattr(clicked_path, '_saved_color', clicked_path.fill_color)
            if hasattr(clicked_path, 'line_ids') and len(clicked_path.line_ids) >= 2:
                try:
                    clicked_path.canvas.itemconfig(clicked_path.line_ids[1], fill=original_color)
                except:
                    pass
            print(f"Путь УДАЛЕН из маршрута")
        else:
            path_list.append(clicked_path)
            if hasattr(clicked_path, 'line_ids') and len(clicked_path.line_ids) >= 2:
                if not hasattr(clicked_path, '_saved_color'):
                    clicked_path._saved_color = clicked_path.fill_color
                try:
                    clicked_path.canvas.itemconfig(clicked_path.line_ids[1], fill="#FF0000")
                except:
                    pass
            print(f"Путь ДОБАВЛЕН в маршрут")

    def on_section_click_in_editor(self, event):
        if not self.route_editor_mode and not getattr(self, 'full_route_editor_mode', False):
            return
        
        from config import sections
        
        clicked_section = None
        for section in sections:
            if section.section_text_id:
                bbox = self.canvas.bbox(section.section_text_id)
                if bbox and (bbox[0] <= event.x <= bbox[2] and bbox[1] <= event.y <= bbox[3]):
                    clicked_section = section
                    break
        
        if not clicked_section:
            return

        is_full = getattr(self, 'full_route_editor_mode', False)

        if is_full:
            self.fr_selected_section = clicked_section
            self.fr_selected_arrow = None
            self.fr_selected_element = None
            print(f"\n[Полный маршрут] Выбрана секция: '{clicked_section.name}'")
            print("Теперь выберите элемент внутри этой секции (кликните на элемент на схеме)")
        else:
            self.selected_section_for_route = clicked_section
            self.selected_arrow_for_route = None
            print(f"\nВыбрана секция: '{clicked_section.name}'")
            print("Теперь выберите стрелку внутри этой секции (кликните на стрелку)")
        
        self.clear_all_sections_highlight()
        if hasattr(clicked_section, 'section_text_id'):
            try:
                clicked_section.canvas.itemconfig(clicked_section.section_text_id, fill="#FF6600")
            except:
                pass

    def on_element_click_in_editor(self, event):
        if not getattr(self, 'full_route_editor_mode', False):
            return
        
        from config import elements
        
        clicked_element = None
        for elem in elements:
            for line_id in elem.line_ids:
                try:
                    bbox = self.canvas.bbox(line_id)
                    if bbox and (bbox[0] <= event.x <= bbox[2] and bbox[1] <= event.y <= bbox[3]):
                        clicked_element = elem
                        break
                except:
                    pass
            if clicked_element:
                break
        
        if not clicked_element:
            return
        
        if self.fr_selected_section:
            if clicked_element not in self.fr_selected_section.elements:
                print(f"Элемент не принадлежит выбранной секции '{self.fr_selected_section.name}'")
                return
            
            element_name = getattr(clicked_element, 'name', '')
            if not element_name:
                element_name = f"elem_{id(clicked_element)}"
            
            if hasattr(clicked_element, 'arrow_type'):
                print(f"[Полный маршрут] Выбрана стрелка: {element_name} из секции '{self.fr_selected_section.name}'")
                self.fr_selected_arrow = element_name
                self.fr_selected_element = clicked_element
                print("Теперь выберите положение (ПКМ на кнопке стрелки → плюс/минус)")
            else:
                element_type = "path" if clicked_element.__class__.__name__ == 'PathElement' else "element"
                print(f"[Полный маршрут] Выбран элемент: {element_name} (тип: {element_type}) из секции '{self.fr_selected_section.name}'")
                self.fr_add_element_direct(clicked_element, element_name, element_type)
        else:
            print("Сначала выберите секцию (кликните на текст секции)")

    def fr_add_element_direct(self, element, element_name, element_type="element"):
        if not getattr(self, 'full_route_editor_mode', False):
            return
        
        duplicate = any(
            a.get("element") == element for a in self.fr_arrows_list
        )
        if duplicate:
            print(f"[Полный маршрут] Элемент {element_name} уже добавлен")
            return
        
        self.fr_arrows_list.append({
            "arrow_number": element_name,
            "arrow_position": "none",
            "element_name": element_name,
            "element_type": element_type,
            "element": element,
            "section": None,
        })
        
        print(f"[Полный маршрут] Добавлен элемент: {element_name} (тип: {element_type})")
        print(f"  Всего элементов: {len(self.fr_arrows_list)}")
        
        self.fr_selected_section = None
        self.fr_selected_element = None

    def fr_add_arrow_direct(self, arrow_number: str, position: str):
        if not getattr(self, 'full_route_editor_mode', False):
            return
        
        arrow_element = None
        from config import elements as global_elements
        for elem in global_elements:
            if hasattr(elem, 'name') and elem.name == arrow_number and hasattr(elem, 'arrow_type'):
                arrow_element = elem
                break
        
        duplicate = any(
            a.get("arrow_number") == arrow_number and a.get("arrow_position") == position
            for a in self.fr_arrows_list
        )
        if duplicate:
            pos_text = "ПЛЮС" if position == "plus" else "МИНУС"
            print(f"[Полный маршрут] Стрелка {arrow_number}/{pos_text} уже добавлена")
            return
        
        self.fr_arrows_list.append({
            "arrow_number": arrow_number,
            "arrow_position": position,
            "section": None,
            "element": arrow_element,
            "element_type": "arrow",
            "element_name": arrow_number,
        })
        
        pos_text = "ПЛЮС" if position == "plus" else "МИНУС"
        print(f"[Полный маршрут] Добавлена стрелка: {arrow_number} ({pos_text})")
        print(f"  Всего элементов: {len(self.fr_arrows_list)}")

    def on_arrow_click_for_route(self, arrow_number):
        is_full = getattr(self, 'full_route_editor_mode', False)
        is_normal = getattr(self, 'route_editor_mode', False)

        if not is_full and not is_normal:
            return

        if is_full:
            current_section = self.fr_selected_section
        else:
            current_section = self.selected_section_for_route

        if is_normal and not current_section:
            print("Сначала выберите секцию")
            return

        if is_full:
            if current_section:
                arrow_in_section = False
                for element in current_section.elements:
                    if hasattr(element, 'name') and element.name == arrow_number:
                        arrow_in_section = True
                        break

                if not arrow_in_section:
                    print(f"Стрелка {arrow_number} не найдена в секции '{current_section.name}'")
                    return
                
                self.fr_selected_arrow = arrow_number
                print(f"[Полный маршрут] Выбрана стрелка {arrow_number} из секции '{current_section.name}'")
                print("Теперь выберите положение (ПКМ на кнопке стрелки → плюс/минус)")
            else:
                self.fr_selected_arrow = arrow_number
                print(f"[Полный маршрут] Выбрана стрелка {arrow_number} (без секции)")
                print("Теперь выберите положение (ПКМ на кнопке стрелки → плюс/минус)")
            return

        if not current_section:
            print("Сначала выберите секцию")
            return

        arrow_in_section = False
        for element in current_section.elements:
            if hasattr(element, 'name') and element.name == arrow_number:
                arrow_in_section = True
                break

        if not arrow_in_section:
            print(f"Стрелка {arrow_number} не найдена в секции '{current_section.name}'")
            return

        self.selected_arrow_for_route = arrow_number

        for element in current_section.elements:
            if hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
                if hasattr(element, 'name') and element.name == arrow_number:
                    if not hasattr(element, '_saved_selected_color'):
                        element._saved_selected_color = element.fill_color                    
                    try:
                        element.canvas.itemconfig(element.line_ids[1], fill="#FF6600")
                    except:
                        pass
                else:
                    original_color = getattr(element, '_saved_selected_color', element.fill_color)
                    try:
                        element.canvas.itemconfig(element.line_ids[1], fill=original_color)
                    except:
                        pass

        print(f"Выбрана стрелка {arrow_number} в секции '{current_section.name}'")
        print("Теперь нажмите на кнопку маршрута")

    def select_arrow_position(self, position):
        self.selected_position = position
        position_text = "ПЛЮС" if position == "plus" else "МИНУС"
        print(f"Выбрано положение: {position_text}")
        print("Нажмите 'Сохранить маршрут' для завершения")

    def fr_select_position(self, position: str):
        self.fr_selected_position = position
        pos_text = "ПЛЮС" if position == "plus" else "МИНУС"

        if self.fr_selected_arrow:
            duplicate = any(
                a.get("arrow_number") == self.fr_selected_arrow and
                a.get("arrow_position") == position
                for a in self.fr_arrows_list
            )
            if not duplicate:
                self.fr_arrows_list.append({
                    "arrow_number": self.fr_selected_arrow,
                    "arrow_position": position,
                    "section": None,
                    "element": self.fr_selected_element,
                    "element_type": "arrow",
                    "element_name": self.fr_selected_arrow,
                })
                sec_name = self.fr_selected_section.name if self.fr_selected_section else "без секции"
                print(f"[Полный маршрут] Добавлена стрелка: {self.fr_selected_arrow} ({pos_text}, {sec_name})")
                print(f"  Всего элементов: {len(self.fr_arrows_list)}")
            else:
                print(f"[Полный маршрут] Стрелка {self.fr_selected_arrow}/{position} уже добавлена")
        else:
            print(f"[Полный маршрут] Выбрано положение: {pos_text}")

        self.fr_selected_section = None
        self.fr_selected_arrow = None
        self.fr_selected_element = None
        self.fr_selected_position = None

    def finish_route_creation(self):
        if not self.selected_end_button:
            print("Не выбрана конечная кнопка")
            messagebox.showwarning("Внимание", "Не выбрана конечная кнопка (1, 2, 4, 6, НАП)", parent=self.root)
            return
        
        if not self.selected_section_for_route:
            print("Не выбрана секция")
            messagebox.showwarning("Внимание", "Не выбрана секция", parent=self.root)
            return
        
        if not self.selected_arrow_for_route:
            print("Не выбрана стрелка внутри секции")
            messagebox.showwarning("Внимание", "Не выбрана стрелка внутри секции", parent=self.root)
            return
        
        if not self.selected_position:
            print("Не выбрано положение стрелки (плюс/минус)")
            messagebox.showwarning("Внимание", "Не выбрано положение стрелки (плюс/минус)", parent=self.root)
            return
        
        self.route_system.create_route(
            end_button=self.selected_end_button,
            arrow_number=self.selected_arrow_for_route,
            arrow_position=self.selected_position,
            paths=self.selected_paths_for_route,
            section=self.selected_section_for_route
        )
        
        position_text = "ПЛЮС" if self.selected_position == "plus" else "МИНУС"
        paths_count = len(self.selected_paths_for_route)
        
        if paths_count > 0:
            print(f"\n МАРШРУТ СОЗДАН!")
            print(f"   Кнопка: {self.selected_end_button}")
            print(f"   Секция: {self.selected_section_for_route.name}")
            print(f"   Стрелка: {self.selected_arrow_for_route} в {position_text}")
            print(f"   Путей: {paths_count}")
            message_text = f"Маршрут для кнопки {self.selected_end_button} создан!\n\nСекция: {self.selected_section_for_route.name}\nСтрелка: {self.selected_arrow_for_route} в {position_text}\nПутей: {paths_count}"
        else:
            print(f"\n МАРШРУТ СОЗДАН (только секция, без путей)!")
            print(f"   Кнопка: {self.selected_end_button}")
            print(f"   Секция: {self.selected_section_for_route.name}")
            print(f"   Стрелка: {self.selected_arrow_for_route} в {position_text}")
            print(f"   Путей: нет (только секция)")
            message_text = f"Маршрут для кнопки {self.selected_end_button} создан!\n\nСекция: {self.selected_section_for_route.name}\nСтрелка: {self.selected_arrow_for_route} в {position_text}\nПутей: нет (только секция)"
        
        self.clear_all_paths_highlight()
        self.clear_all_sections_highlight()
        
        answer = messagebox.askyesno(
            "Маршрут создан",
            f"{message_text}\n\nСоздать еще один маршрут?",
            parent=self.root
        )
        
        self.selected_paths_for_route = []
        self.selected_section_for_route = None
        self.selected_arrow_for_route = None
        self.selected_end_button = None
        self.selected_position = None
        
        if not answer:
            self.route_editor_mode = False
            self.set_led_state("Редактор маршрутов", False)
            print("Режим редактора маршрутов выключен")
        else:
            self.highlight_paths_for_addition()
            self.highlight_sections_for_selection()
            print("\n Продолжаем создание маршрутов:")

    def clear_all_routes(self):
        if not DraggableMixin.engineer_mode:
            print("Сначала войдите в режим инженера")
            return
        
        result = messagebox.askyesno(
            "Подтверждение",
            "Вы уверены, что хотите удалить ВСЕ маршруты?\nЭто действие нельзя отменить.",
            parent=self.root
        )
        
        if result:
            self.route_system.remove_all_routes()
            
            self.selected_paths_for_route = []
            self.selected_section_for_route = None
            self.selected_arrow_for_route = None
            self.selected_end_button = None
            self.selected_position = None
            
            self.route_system.reset_all_highlights()
            
            print(" Все маршруты удалены")
            messagebox.showinfo("Все маршруты успешно удалены", parent=self.root)

    def delete_selected_route(self):
        if not DraggableMixin.engineer_mode:
            print("Сначала войдите в режим инженера")
            return
        
        if not self.selected_section_for_route or not self.selected_arrow_for_route:
            print("Сначала выберите секцию и стрелку для удаления маршрута")
            messagebox.showwarning(
                "Внимание",
                "Сначала выберите:\n1. Секцию (кликните на текст секции)\n2. Стрелку внутри секции",
                parent=self.root
            )
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Удаление маршрута")
        dialog.geometry("300x200")
        dialog.configure(bg="#333333")
        dialog.transient(self.root)
        dialog.grab_set()
        
        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 300) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 200) // 2
        dialog.geometry(f"+{x}+{y}")
        
        tk.Label(
            dialog,
            text=f"Секция: {self.selected_section_for_route.name}",
            font=("Times New Roman", 12),
            bg="#333333",
            fg="white",
            pady=10
        ).pack()
        
        tk.Label(
            dialog,
            text=f"Стрелка: {self.selected_arrow_for_route}",
            font=("Times New Roman", 12),
            bg="#333333",
            fg="white",
            pady=5
        ).pack()
        
        tk.Label(
            dialog,
            text="Выберите положение стрелки для удаления маршрута:",
            font=("Times New Roman", 10),
            bg="#333333",
            fg="#AAAAAA",
            pady=10
        ).pack()
        
        btn_frame = tk.Frame(dialog, bg="#333333")
        btn_frame.pack(pady=15)
        
        def delete_route(position):
            route_to_delete = None
            for route in self.route_system.rules:
                if (route.section == self.selected_section_for_route and
                    route.arrow_number == self.selected_arrow_for_route and
                    route.arrow_position == position):
                    route_to_delete = route
                    break
            
            if route_to_delete:
                route_to_delete.reset_paths_highlight(self.canvas)
                if route_to_delete.arrow_position == "minus":
                    route_to_delete.reset_section_highlight(self.canvas)
                else:
                    route_to_delete.reset_single_arrow_highlight(self.canvas)
                
                self.route_system.rules.remove(route_to_delete)
                
                if route_to_delete.end_button in self.route_system._current_active_routes:
                    del self.route_system._current_active_routes[route_to_delete.end_button]
                if self.route_system.active_route == route_to_delete:
                    self.route_system.active_route = None
                
                for button_name in ["1", "2", "4", "6", "НАП"]:
                    self.set_route_button_state(button_name, False, None)
                
                position_text = "ПЛЮС" if position == "plus" else "МИНУС"
                print(f"Маршрут для стрелки {self.selected_arrow_for_route} в {position_text} удален")
                
                dialog.destroy()
                messagebox.showinfo("Успех", f"Маршрут для стрелки {self.selected_arrow_for_route} в {position_text} успешно удален", parent=self.root)
            else:
                position_text = "ПЛЮС" if position == "plus" else "МИНУС"
                messagebox.showwarning("Не найдено", f"Маршрут для стрелки {self.selected_arrow_for_route} в {position_text} не найден", parent=self.root)
        
        tk.Button(
            btn_frame,
            text="ПЛЮС (+)",
            command=lambda: delete_route("plus"),
            bg="#444444",
            fg="white",
            padx=20,
            pady=5,
            font=("Times New Roman", 11)
        ).pack(side="left", padx=10)
        
        tk.Button(
            btn_frame,
            text="МИНУС (-)",
            command=lambda: delete_route("minus"),
            bg="#444444",
            fg="white",
            padx=20,
            pady=5,
            font=("Times New Roman", 11)
        ).pack(side="left", padx=10)

    def start_full_route_editor_mode(self):
        if not DraggableMixin.engineer_mode:
            print("Сначала войдите в режим инженера")
            return

        self.full_route_editor_mode = not self.full_route_editor_mode
        self.set_led_state("Полные маршруты", self.full_route_editor_mode)

        if self.full_route_editor_mode:
            if self.route_editor_mode:
                self.route_editor_mode = False
                self.set_led_state("Редактор маршрутов", False)
                self.clear_all_paths_highlight()
                self.clear_all_sections_highlight()

            self.fr_selected_paths = []
            self.fr_selected_section = None
            self.fr_selected_arrow = None
            self.fr_selected_element = None
            self.fr_selected_button = None
            self.fr_selected_position = None
            self.fr_arrows_list = []

            print("\nРЕЖИМ СОЗДАНИЯ ПОЛНОГО МАРШРУТА:")
            print("1. (ОПЦИОНАЛЬНО) Кликайте на ПУТИ — добавляются в маршрут")
            print("2. Нажмите на СЕКЦИЮ (текст) — выбор секции")
            print("3. Затем кликните на ЛЮБОЙ ЭЛЕМЕНТ внутри выбранной секции на схеме")
            print("   → Элемент добавится как отдельный объект")
            print("4. Для стрелок выберите ПОЛОЖЕНИЕ (плюс/минус) через ПКМ на кнопке стрелки")
            print("5. ИЛИ добавьте стрелку через ПКМ на кнопке стрелки в панели")
            print("6. Нажмите на кнопку маршрута (1,2,4,6,НАП)")
            print("7. Нажмите 'Сохранить полный маршрут'")

            self.highlight_paths_for_addition()
            self.highlight_sections_for_selection()
        else:
            self.clear_all_paths_highlight()
            self.clear_all_sections_highlight()
            self.fr_selected_paths = []
            self.fr_selected_section = None
            self.fr_selected_arrow = None
            self.fr_selected_element = None
            self.fr_selected_button = None
            self.fr_selected_position = None
            self.fr_arrows_list = []
            print("Режим редактора полных маршрутов выключен")

    def _fr_path_right_click(self, event, path_elem):
        if not getattr(self, 'full_route_editor_mode', False):
            return
        path_name = getattr(path_elem, 'name', '?') or '?'
        menu = tk.Menu(self.root, tearoff=0, bg="#333333", fg="white",
                       activebackground="#555555", activeforeground="white")
        menu.add_command(label=f"Путь «{path_name}» → привязать к кнопке:",
                         state="disabled", font=("Times New Roman", 10))
        menu.add_separator()
        for btn_name in ["1", "2", "4", "6", "НАП", "2 - 4"]:
            count = len(self.full_route_system.get_routes_for_button(btn_name))
            label = f"  Кнопка  {btn_name}"
            if count:
                label += f"  ({count} марш.)"
            menu.add_command(
                label=label,
                command=lambda b=btn_name, p=path_elem: self._fr_save_path_to_button(p, b),
                font=("Times New Roman", 12))
        menu.post(event.x_root, event.y_root)

    def _fr_save_path_to_button(self, path_elem, button_name: str):
        path_name = getattr(path_elem, 'name', '?') or '?'
        for existing in self.full_route_system.get_routes_for_button(button_name):
            if (existing.paths == [path_elem] and not existing.arrows):
                self.full_route_system.routes.remove(existing)
                existing.unhighlight(self.canvas)
                if hasattr(path_elem, 'line_ids') and len(path_elem.line_ids) >= 2:
                    try:
                        orig = getattr(path_elem, '_saved_color', path_elem.fill_color)
                        path_elem.canvas.itemconfig(path_elem.line_ids[1], fill="#00FFAA")
                    except:
                        pass
                print(f"[Полный маршрут] Путь «{path_name}» откреплён от кнопки {button_name}")
                return

        self.full_route_system.create_route(
            end_button=button_name,
            arrows=[],
            paths=[path_elem],
        )
        if hasattr(path_elem, 'line_ids') and len(path_elem.line_ids) >= 2:
            try:
                if not hasattr(path_elem, '_saved_color'):
                    path_elem._saved_color = path_elem.fill_color
                path_elem.canvas.itemconfig(path_elem.line_ids[1], fill="#FF0000")
            except:
                pass
        print(f"[Полный маршрут] Путь «{path_name}» привязан к кнопке {button_name}")

    def finish_full_route_creation(self):
        if not self.fr_selected_button:
            messagebox.showwarning("Внимание", "Не выбрана конечная кнопка (1, 2, 4, 6, НАП)", parent=self.root)
            return
        if not self.fr_arrows_list and not self.fr_selected_paths:
            messagebox.showwarning("Внимание",
                "Маршрут пустой — добавьте хотя бы один путь или элемент.",
                parent=self.root)
            return

        self.full_route_system.create_route(
            end_button=self.fr_selected_button,
            arrows=self.fr_arrows_list,
            paths=self.fr_selected_paths,
        )

        arrows_text = "\n".join(
            f"  • {a.get('element_name', a.get('arrow_number', '?'))} — {'ПЛЮС' if a.get('arrow_position') == 'plus' else 'МИНУС' if a.get('arrow_position') == 'minus' else 'элемент'}"
            for a in self.fr_arrows_list
        )
        message_text = (
            f"Полный маршрут для кнопки {self.fr_selected_button} создан!\n\n"
            f"Элементы:\n{arrows_text}\n"
            f"Путей: {len(self.fr_selected_paths) or 'нет'}"
        )

        self.clear_all_paths_highlight()
        self.clear_all_sections_highlight()

        answer = messagebox.askyesno(
            "Полный маршрут создан",
            f"{message_text}\n\nСоздать ещё один полный маршрут?",
            parent=self.root
        )

        self.fr_selected_paths = []
        self.fr_selected_section = None
        self.fr_selected_arrow = None
        self.fr_selected_element = None
        self.fr_selected_button = None
        self.fr_selected_position = None
        self.fr_arrows_list = []

        if not answer:
            self.full_route_editor_mode = False
            self.set_led_state("Полные маршруты", False)
        else:
            self.highlight_paths_for_addition()
            self.highlight_sections_for_selection()

    def clear_all_full_routes(self):
        if not DraggableMixin.engineer_mode:
            return
        result = messagebox.askyesno(
            "Подтверждение",
            "Удалить ВСЕ полные маршруты?",
            parent=self.root
        )
        if result:
            self.full_route_system.remove_all_routes()
            self.fr_selected_paths = []
            self.fr_selected_section = None
            self.fr_selected_arrow = None
            self.fr_selected_element = None
            self.fr_selected_button = None
            self.fr_selected_position = None
            messagebox.showinfo("Готово", "Все полные маршруты удалены", parent=self.root)

    def delete_selected_full_route(self):
        if not DraggableMixin.engineer_mode:
            return

        rules = self.full_route_system.routes
        if not rules:
            messagebox.showinfo("Нет маршрутов", "Нет созданных полных маршрутов.", parent=self.root)
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Удалить полный маршрут")
        dialog.configure(bg="#2b2b2b")
        dialog.transient(self.root)
        dialog.grab_set()
        w, h = 520, 400
        x = self.root.winfo_x() + (self.root.winfo_width() - w) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - h) // 2
        dialog.geometry(f"{w}x{h}+{x}+{y}")

        tk.Label(dialog, text="Выберите маршрут для удаления:",
                 font=("Times New Roman", 13, "bold"),
                 bg="#2b2b2b", fg="white").pack(pady=(14, 6))

        list_frame = tk.Frame(dialog, bg="#1e1e1e")
        list_frame.pack(fill="both", expand=True, padx=14, pady=6)

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set,
                             bg="#1e1e1e", fg="white", font=("Times New Roman", 11),
                             selectbackground="#555555", activestyle="none",
                             relief="flat", bd=0)
        listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=listbox.yview)

        for i, r in enumerate(rules):
            arrows_text = ", ".join(
                f"{a.get('element_name', a.get('arrow_number', '?'))}({'+' if a.get('arrow_position') == 'plus' else '-' if a.get('arrow_position') == 'minus' else 'э'})"
                for a in r.arrows
            ) if r.arrows else "только пути"
            paths_text = f"{len(r.paths)}п" if r.paths else ""
            active_mark = " ●" if self.full_route_system.is_active_for_button(r.end_button) else ""
            label = f"#{i+1} Кнопка {r.end_button}{active_mark}  [{arrows_text}]  {paths_text}"
            listbox.insert(tk.END, label)

        def do_delete():
            sel = listbox.curselection()
            if not sel:
                messagebox.showwarning("Внимание", "Выберите маршрут из списка", parent=dialog)
                return
            idx = sel[0]
            found = rules[idx]
            found.unhighlight(self.canvas)
            active = self.full_route_system.active_routes.get(found.end_button, [])
            if found in active:
                active.remove(found)
                if not active:
                    self.full_route_system.active_routes.pop(found.end_button, None)
                    self.set_route_button_state(found.end_button, False, None)
            self.full_route_system.routes.remove(found)
            dialog.destroy()
            messagebox.showinfo("Готово", f"Маршрут удалён: {found.name}", parent=self.root)

        btn_f = tk.Frame(dialog, bg="#2b2b2b")
        btn_f.pack(pady=12)
        tk.Button(btn_f, text="Удалить выбранный", command=do_delete,
                  bg="#882222", fg="white", padx=20, pady=6,
                  font=("Times New Roman", 12, "bold"), relief="flat").pack(side="left", padx=10)
        tk.Button(btn_f, text="Закрыть", command=dialog.destroy,
                  bg="#444444", fg="white", padx=20, pady=6,
                  font=("Times New Roman", 12), relief="flat").pack(side="left", padx=10)

    def show_full_routes_list(self):
        if not DraggableMixin.engineer_mode:
            return

        rules = self.full_route_system.routes
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Полные маршруты — всего: {len(rules)}")
        dialog.configure(bg="#2b2b2b")
        dialog.transient(self.root)
        dialog.resizable(True, True)

        w, h = 640, 480
        x = self.root.winfo_x() + (self.root.winfo_width() - w) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - h) // 2
        dialog.geometry(f"{w}x{h}+{x}+{y}")

        tk.Label(dialog, text=f"Создано полных маршрутов: {len(rules)}",
                 font=("Times New Roman", 15, "bold"),
                 bg="#2b2b2b", fg="white").pack(pady=(16, 6))

        frame = tk.Frame(dialog, bg="#2b2b2b")
        frame.pack(fill="both", expand=True, padx=16, pady=8)

        canvas_scroll = tk.Canvas(frame, bg="#1e1e1e", highlightthickness=0)
        scrollbar = tk.Scrollbar(frame, orient="vertical", command=canvas_scroll.yview)
        canvas_scroll.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas_scroll.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas_scroll, bg="#1e1e1e")
        win_id = canvas_scroll.create_window((0, 0), window=inner, anchor="nw")

        def on_configure(event):
            canvas_scroll.configure(scrollregion=canvas_scroll.bbox("all"))
            canvas_scroll.itemconfig(win_id, width=canvas_scroll.winfo_width())

        inner.bind("<Configure>", on_configure)
        canvas_scroll.bind("<Configure>", on_configure)

        if not rules:
            tk.Label(inner, text="Нет созданных полных маршрутов.",
                     font=("Times New Roman", 13), bg="#1e1e1e", fg="#888888",
                     pady=30).pack()
        else:
            for i, route in enumerate(rules):
                is_active = self.full_route_system.is_active_for_button(route.end_button)
                status_color = "#FF4444" if is_active else "#888888"
                status_text = "● АКТИВЕН" if is_active else "○ неактивен"

                row = tk.Frame(inner, bg="#2a2a2a", relief="flat", bd=0)
                row.pack(fill="x", padx=8, pady=4)

                header = tk.Frame(row, bg="#333333")
                header.pack(fill="x")
                tk.Label(header,
                         text=f"#{i+1}  Кнопка: {route.end_button}",
                         font=("Times New Roman", 13, "bold"),
                         bg="#333333", fg="white",
                         padx=10, pady=6, anchor="w").pack(side="left", fill="x", expand=True)
                tk.Label(header, text=status_text,
                         font=("Times New Roman", 11),
                         bg="#333333", fg=status_color,
                         padx=10).pack(side="right")

                arrows_frame = tk.Frame(row, bg="#2a2a2a")
                arrows_frame.pack(fill="x", padx=12, pady=(4, 2))
                tk.Label(arrows_frame,
                         text=f"Элементов: {len(route.arrows)}",
                         font=("Times New Roman", 11, "bold"),
                         bg="#2a2a2a", fg="#AAAAAA", anchor="w").pack(fill="x")
                for j, a in enumerate(route.arrows):
                    if a.get("element_type") == "arrow":
                        pos_text = "ПЛЮС (+)" if a.get("arrow_position") == "plus" else "МИНУС (−)"
                        name = a.get("arrow_number", a.get("element_name", "?"))
                        sec_name = a.get("section").name if a.get("section") else "—"
                        tk.Label(arrows_frame,
                                 text=f"  {j+1}. Стрелка {name}  →  {pos_text}  (секция: {sec_name})",
                                 font=("Times New Roman", 11),
                                 bg="#2a2a2a", fg="white", anchor="w").pack(fill="x")
                    else:
                        name = a.get("element_name", "элемент")
                        elem_type = a.get("element_type", "элемент")
                        sec_name = a.get("section").name if a.get("section") else "—"
                        tk.Label(arrows_frame,
                                 text=f"  {j+1}. {elem_type}: {name}  (секция: {sec_name})",
                                 font=("Times New Roman", 11),
                                 bg="#2a2a2a", fg="white", anchor="w").pack(fill="x")

                paths_frame = tk.Frame(row, bg="#2a2a2a")
                paths_frame.pack(fill="x", padx=12, pady=(2, 6))
                paths_names = ", ".join(
                    getattr(p, 'name', '?') for p in route.paths
                ) if route.paths else "нет"
                tk.Label(paths_frame,
                         text=f"Пути: {paths_names}",
                         font=("Times New Roman", 11),
                         bg="#2a2a2a", fg="#CCCCCC", anchor="w").pack(fill="x")

        tk.Button(dialog, text="Закрыть", command=dialog.destroy,
                  bg="#444444", fg="white", padx=30, pady=8,
                  font=("Times New Roman", 12, "bold"), relief="flat").pack(pady=14)

    def set_route_button_state(self, button_name: str, active: bool, color: str = None):
        if button_name in self.route_buttons:
            btn = self.route_buttons[button_name]
            if hasattr(btn, 'oval'):
                # Всегда возвращаем исходный цвет, независимо от active/color
                btn.itemconfig(btn.oval, fill=btn.original_fill)

    def apply_full_route_indicators(self, route):
        if not route:
            return
        
        end_button = route.end_button
        if end_button in self.route_buttons:
            color = route.get_highlight_color() or "#FFD700"
            self.set_route_button_state(end_button, True, color)
            print(f"[UI] Подсветка кнопки {end_button} цветом {color} для маршрута {route.name}")

    def clear_full_route_indicators(self, route):
        if not route:
            return
        
        end_button = route.end_button
        if end_button in self.route_buttons:
            self.set_route_button_state(end_button, False, None)
            print(f"[UI] Снятие подсветки кнопки {end_button} для маршрута {route.name}")

    def setup_bindings(self):
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<Button-1>", self.on_path_click_in_editor, add=True)
        self.canvas.bind("<Button-1>", self.on_section_click_in_editor, add=True)
        self.canvas.bind("<Button-1>", self.on_element_click_in_editor, add=True)
        self.root.bind("<Key>", self.on_key)

    def on_canvas_click(self, event):
        if self.section_creation_mode and DraggableMixin.engineer_mode:
            for element in elements:
                for line_id in element.line_ids:
                    bbox = self.canvas.bbox(line_id)
                    if bbox and (bbox[0] <= event.x <= bbox[2] and bbox[1] <= event.y <= bbox[3]):
                        if element not in self.selected_for_section:
                            self.selected_for_section.append(element)
                            print(f"Элемент добавлен. Всего: {len(self.selected_for_section)}")
                        return

    def on_key(self, event):
        if not DraggableMixin.engineer_mode or not DraggableMixin.selected_element:
            return
        
        dx = dy = 0
        if event.keysym == "Up": dy = -1
        elif event.keysym == "Down": dy = 1
        elif event.keysym == "Left": dx = -1
        elif event.keysym == "Right": dx = 1
        else: return
        
        selected = DraggableMixin.selected_element
        
        if hasattr(selected, 'section') and selected.section:
            if event.state & 0x0001:
                if hasattr(selected, 'move_text_by'):
                    selected.move_text_by(dx, dy)
            else:
                selected.section.move_by(dx, dy)
            return
        
        if isinstance(selected, Section):
            if event.state & 0x0001:
                if hasattr(selected, 'move_text_by'):
                    selected.move_text_by(dx, dy)
            else:
                selected.move_by(dx, dy)
            return
        
        if hasattr(selected, 'move_by'):
            selected.move_by(dx, dy)

    # ===== НОВЫЙ МЕТОД: _restore_ui_state =====
    def _restore_ui_state(self):

        if self._state_restored:
            print("[UI] Состояние уже было восстановлено")
            return
        
        print("[UI] Восстановление состояния после подключения...")
        
        if not self.state_manager.snapshot:
            self.state_manager.snapshot = self.state_manager._load_from_file()
        
        if self.state_manager.snapshot:
            restored = self.state_manager.restore_state(self, force_restore=False)
            if restored:
                self._force_sync_all_arrows()
                self._restore_active_routes()
                # Применяем блокировку к стрелкам
                self._apply_lock_to_switches()
                self.show_notification("Состояние восстановлено из сохранённой копии", "success")
                print("[UI] Состояние восстановлено из снапшота")
            else:
                # Восстановление не разрешено (новый сеанс сервера) — сбрасываем схему
                print("[UI] Восстановление не разрешено — сбрасываем схему в начальное состояние")
                self._reset_schema_to_initial()
        else:
            print("[UI] Нет сохранённого состояния для восстановления")
        
        # Всегда синхронизируем с сервером (получаем актуальное состояние)
        self.sync_with_server()
        self._state_restored = True

    def _apply_lock_to_switches(self):
       
        if not hasattr(self, 'lock_manager') or self.lock_manager.active_route_id is None:
            return
        
        locked_switches = self.lock_manager.active_lock.locked_switches if self.lock_manager.active_lock else []
        
        for arrow_number in locked_switches:
            if arrow_number in self.arrow_states:
                self.arrow_states[arrow_number]["controls_disabled"] = True
                print(f"[UI] Стрелка {arrow_number} заблокирована (восстановление блокировки)")
                # Обновляем индикатор
                self.update_rect_indicator_color(arrow_number)

    def _reset_schema_to_initial(self):

        print("[UI] Сброс схемы в начальное состояние...")
        from config import elements, sections
        
        # Сбрасываем все активные маршруты
        if hasattr(self, 'full_route_system'):
            self.full_route_system.deactivate_all()
        self._active_routes.clear()
        
        # Сбрасываем цвета путей
        for elem in elements:
            try:
                if elem.__class__.__name__ == 'PathElement':
                    if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                        orig = getattr(elem, 'fill_color', 'black')
                        elem.canvas.itemconfig(elem.line_ids[1], fill=orig)
            except Exception:
                pass
        
        # Сбрасываем цвета стрелок
        for elem in elements:
            try:
                if hasattr(elem, 'arrow_type'):
                    orig = getattr(elem, 'fill_color', 'black')
                    if hasattr(elem, 'horizontal_fill_ids'):
                        for fid in elem.horizontal_fill_ids:
                            try:
                                elem.canvas.itemconfig(fid, fill=orig)
                            except Exception:
                                pass
                    if hasattr(elem, 'diagonal_fill_ids'):
                        for fid in elem.diagonal_fill_ids:
                            try:
                                elem.canvas.itemconfig(fid, fill=orig)
                            except Exception:
                                pass
                    if hasattr(elem, 'line_ids') and len(elem.line_ids) >= 2:
                        try:
                            elem.canvas.itemconfig(elem.line_ids[1], fill=orig)
                        except Exception:
                            pass
            except Exception:
                pass
        
        # Сбрасываем поездные сигналы в красный
        for btn in list(self.train_signal_colors.keys()):
            self.train_signal_colors[btn] = "red"
            sig = self.train_signal_bindings.get(btn)
            if sig:
                self.set_signal_color(sig, "red", force=True)
        
        # Сбрасываем маневровые сигналы в синий
        for btn in list(self.shunting_signal_colors.keys()):
            self.shunting_signal_colors[btn] = "blue"
            sig = self.shunting_signal_bindings.get(btn)
            if sig:
                self.set_signal_color(sig, "blue", force=True)
        
        # Сбрасываем секции
        for section in sections:
            try:
                if hasattr(section, 'section_text_id') and section.section_text_id:
                    section.canvas.itemconfig(section.section_text_id, fill='black')
            except Exception:
                pass
        
        self._saved_colors.clear()
        print("[UI] Схема сброшена в начальное состояние")

    # ===== НОВЫЙ МЕТОД: _restore_active_routes =====
    def _restore_active_routes(self):
        
        print("[UI] Восстановление активных маршрутов...")
        
        snapshot = self.state_manager.snapshot
        if not snapshot:
            return
        
        # Восстанавливаем активные маршруты из snapshot
        active_routes = snapshot.get("active_routes", [])
        full_active_routes = snapshot.get("full_active_routes", [])
        
        # Восстанавливаем обычные маршруты
        for route_name in active_routes:
            if route_name.startswith("LOG_"):
                continue
            print(f"[UI] Восстановление маршрута: {route_name}")
            self.highlight_route_by_name(route_name, "#FFD700")
            # Отправляем на сервер
            server_route_name = self.get_server_route_name_from_route(route_name)
            if server_route_name:
                self.send_command_to_server("set_route", route=server_route_name)
        
        # Восстанавливаем полные маршруты
        for route_data in full_active_routes:
            end_button = route_data.get("end_button")
            route_id = route_data.get("route_id")
            color = route_data.get("color", "#FFD700")
            
            if end_button and route_id:
                print(f"[UI] Восстановление полного маршрута: {route_id} на кнопку {end_button}")
                # Активируем через FullRouteSystem — skip_arrow_move=True, т.к.
                # стрелки уже в нужном положении, только восстанавливаем подсветку.
                self.full_route_system.activate(end_button, route_id=route_id, color=color, skip_arrow_move=True)
                # Отправляем на сервер
                server_route_name = self.get_server_route_name(route_id)
                if server_route_name:
                    self.send_command_to_server("set_route", route=server_route_name)
        
        print(f"[UI] Восстановлено {len(active_routes)} маршрутов и {len(full_active_routes)} полных маршрутов")

    # НОВЫЙ МЕТОД: save_current_state 
    def save_current_state(self):
        
        # Блокируем сохранение если сервер завершился штатно —
        # файл уже удалён в _on_server_shutdown, перезаписывать нельзя
        if getattr(self, '_skip_next_save', False):
            self._skip_next_save = False
            print("[UI] Сохранение пропущено (штатное завершение сервера)")
            return

        print("[UI] Сохранение состояния...")
        if hasattr(self, 'state_manager'):
            server_running = self.connection_status
            self.state_manager.save_state(self, server_was_running=server_running)
            print(f"[UI] Состояние сохранено (сервер был {'запущен' if server_running else 'остановлен'})")
        else:
            print("[UI] StateManager не найден!")

    # НОВЫЙ МЕТОД: on_server_state_update 
    def on_server_state_update(self, state_data: dict):
        
        print(f"[UI] Получено обновление состояния от сервера: {len(state_data)} устройств")
        
        if hasattr(self, 'state_manager'):
            self.state_manager.update_from_server(state_data)
        
        for device_name, attrs in state_data.items():
            for attr, value in attrs.items():
                self.sync_device_state(device_name, attr, value)

    # НОВЫЙ МЕТОД: _force_sync_all_arrows 
    def _force_sync_all_arrows(self):
        
        print("[UI] Принудительная синхронизация всех стрелок...")
        
        for btn, arrow in self.arrow_bindings.items():
            if arrow and btn in self.arrow_states:
                state = self.arrow_states[btn].get("state")
                
                # Если состояние "no_control" - восстанавливаем его
                if state == "no_control":
                    print(f"[UI] Восстановление 'Нет контроля' для стрелки {btn}")
                    self._apply_no_control_state(btn)
                    continue
                
                # Если состояние "moving" - пропускаем, ждём обновления от сервера
                if state == "moving":
                    print(f"[UI] Стрелка {btn} в движении, ожидаем обновления от сервера")
                    continue
                
                # Восстанавливаем нормальное состояние
                if state and state != "moving":
                    print(f"[UI] Синхронизация стрелки {btn} -> {state}")
                    # Сначала останавливаем анимацию
                    try:
                        from animation import stop_animation_for_arrow
                        stop_animation_for_arrow(arrow)
                    except:
                        pass
                    
                    # Применяем состояние
                    self._apply_arrow_state(btn, state)
                    self._sync_arrow_visual(btn, state)
                    self.update_rect_indicator_color(btn)
        
        # Дополнительная синхронизация: проверяем все стрелки, которые могли быть пропущены
        for btn in ["1", "2", "4", "6"]:
            if btn not in self.arrow_bindings or self.arrow_bindings[btn] is None:
                # Пытаемся найти стрелку на схеме
                from config import elements
                for elem in elements:
                    if hasattr(elem, 'name') and elem.name == btn and hasattr(elem, 'arrow_type'):
                        self.arrow_bindings[btn] = elem
                        # Определяем состояние по визуальному классу
                        real_state = self.get_real_arrow_state(elem)
                        if real_state:
                            self._apply_arrow_state(btn, real_state)
                            self._sync_arrow_visual(btn, real_state)
                            self.update_rect_indicator_color(btn)
                            print(f"[UI] Найдена и синхронизирована стрелка {btn} -> {real_state}")
                        break
        
        print("[UI] Принудительная синхронизация всех стрелок завершена")