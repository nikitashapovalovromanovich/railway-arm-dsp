import asyncio
import json
import threading
import re
from typing import Dict, Any, Optional
from tkinter import messagebox
from logger import logger
from datetime import datetime

try:
    import websockets
    WEBSOCKETS_AVAILABLE = True
except ImportError:
    WEBSOCKETS_AVAILABLE = False
    print("Модуль websockets не установлен")


class WebSocketClient:
    def __init__(self, ui_manager):
        self.ui_manager = ui_manager
        self.websocket = None
        self.connected = False
        self.loop = None
        self.thread = None
        self.url = "ws://192.168.1.3:8765"
        
        # НАСТРОЙКА ЗАДЕРЖКИ (в секундах)
        self.command_delay = 3.0  # 3 секунды задержки перед выполнением
        
        self.callbacks = {
            "init": self._on_init,
            "update": self._on_update,
            "ack": self._on_ack,
            "server_shutdown": self._on_server_shutdown
        }
        
        self.pending_commands = []
        self.send_queue = asyncio.Queue()
        self.is_sending = False
        self._send_task = None
        self._log_queue = []
        self._was_connected = False
        self._server_shutdown_received = False
        
        if not WEBSOCKETS_AVAILABLE:
            print("WebSocket клиент не может работать: модуль websockets не установлен")
        
    def connect(self, url: str = None):
        if not WEBSOCKETS_AVAILABLE:
            self.ui_manager.show_notification("Модуль websockets не установлен.")
            return
            
        if url:
            self.url = url
            
        if self.connected:
            print("Уже подключено")
            return
            
        print(f"Подключение к {self.url}...")
        
        self.thread = threading.Thread(target=self._run_async_loop, daemon=True)
        self.thread.start()
        
    def _run_async_loop(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self._connect_and_listen())
        
    async def _connect_and_listen(self):
        while True:
            try:
                async with websockets.connect(self.url, ping_interval=None) as websocket:
                    self.websocket = websocket
                    self.connected = True
                    self._was_connected = True
                    self._server_shutdown_received = False
                    print("WebSocket подключен")
                    
                    self.ui_manager.root.after(0, self._on_connected)
                    
                    self._send_task = asyncio.create_task(self._process_send_queue())
                    
                    await self._receive_loop(websocket)
                    
            except ConnectionRefusedError:
                print(f"Не удалось подключиться к {self.url}. Сервер не запущен?")
                self.connected = False
                self.ui_manager.root.after(0, self._on_disconnected)
                await asyncio.sleep(3)
            except Exception as e:
                print(f"Ошибка WebSocket: {e}")
                self.connected = False
                self.ui_manager.root.after(0, self._on_disconnected)
                await asyncio.sleep(3)
                
    async def _receive_loop(self, websocket):
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    print(f"[WS] Получено: {data}")
                    await self._handle_message(data)
                except json.JSONDecodeError as e:
                    print(f"Ошибка парсинга JSON: {e}")
                    print(f"Получено: {message}")
                except Exception as e:
                    print(f"Ошибка обработки сообщения: {e}")
        except websockets.exceptions.ConnectionClosed:
            print("Соединение закрыто")
            self.connected = False
            self.ui_manager.root.after(0, self._on_disconnected)
            
    async def _handle_message(self, data: Dict):
        msg_type = data.get("type")
        
        if msg_type in self.callbacks:
            self.ui_manager.root.after(0, lambda: self.callbacks[msg_type](data))
        else:
            print(f"Неизвестный тип сообщения: {msg_type}")
            print(f"Данные: {data}")
            
    def _on_init(self, data: Dict):
        state = data.get("data", {})
        session_id = data.get("session_id", "")
        print(f"\n[INIT] Получено начальное состояние, session_id={session_id[:8] if session_id else 'N/A'}…")
        logger.log("[CLIENT] Получено начальное состояние от сервера")
        
        if hasattr(self.ui_manager, 'state_manager') and session_id:
            self.ui_manager.state_manager.set_server_session_id(session_id)
        
        if hasattr(self.ui_manager, 'state_manager'):
            self.ui_manager.state_manager.update_from_server({"server_state": state})
            print("[WS] Состояние сохранено в StateManager")
        
        for device_name, attrs in state.items():
            if device_name in ["1VK", "2VK", "4VK", "6VK"]:
                button_num = device_name[0]
                if button_num not in self.ui_manager.arrow_states:
                    self.ui_manager.arrow_states[button_num] = {}
                if attrs.get("NoControl"):
                    self.ui_manager.arrow_states[button_num]["state"] = "no_control"
                elif attrs.get("IsMoving"):
                    self.ui_manager.arrow_states[button_num]["state"] = "moving"
                elif attrs.get("SensorPlus"):
                    self.ui_manager.arrow_states[button_num]["state"] = "plus"
                elif attrs.get("SensorMinus"):
                    self.ui_manager.arrow_states[button_num]["state"] = "minus"
                print(f"[INIT] Предзаполнение arrow_states[{button_num}] = {self.ui_manager.arrow_states[button_num]}")
        
        self.ui_manager.set_connection_status(True)
        
        for device_name, attrs in state.items():
            for attr, value in attrs.items():
                print(f"[INIT] {device_name}.{attr} = {value}")
                self.ui_manager.sync_device_state(device_name, attr, value)
        
        for device_name, attrs in state.items():
            if "color" in attrs:
                color = attrs["color"]
                if color:
                    self.ui_manager.apply_color_from_server(device_name, color)
        
        self.ui_manager.show_notification("Получено состояние от сервера", "success")

    def _on_update(self, data: Dict):
        update_data = data.get("data", {})
        
        obj_name = update_data.get("object")
        var_name = update_data.get("variable")
        value = update_data.get("value")
        color = update_data.get("color")
        
        print(f"[WS] ========== UPDATE ==========")
        print(f"[WS] obj_name: {obj_name}")
        print(f"[WS] var_name: {var_name}")
        print(f"[WS] value: {value}")
        print(f"[WS] color: {color}")
        
        if obj_name and var_name is not None:
            if hasattr(self.ui_manager, 'state_manager'):
                if not hasattr(self.ui_manager.state_manager.snapshot, 'device_states'):
                    self.ui_manager.state_manager.snapshot['device_states'] = {}
                key = f"{obj_name}_{var_name}"
                self.ui_manager.state_manager.snapshot['device_states'][key] = value
                
                if obj_name in ["1VK", "2VK", "4VK", "6VK"]:
                    button_num = obj_name[0]
                    if var_name == "SensorPlus" and value:
                        if 'arrow_states' not in self.ui_manager.state_manager.snapshot:
                            self.ui_manager.state_manager.snapshot['arrow_states'] = {}
                        self.ui_manager.state_manager.snapshot['arrow_states'][button_num] = {
                            "state": "plus",
                            "controls_disabled": False
                        }
                    elif var_name == "SensorMinus" and value:
                        if 'arrow_states' not in self.ui_manager.state_manager.snapshot:
                            self.ui_manager.state_manager.snapshot['arrow_states'] = {}
                        self.ui_manager.state_manager.snapshot['arrow_states'][button_num] = {
                            "state": "minus",
                            "controls_disabled": False
                        }
                    elif var_name == "NoControl" and value:
                        if 'arrow_states' not in self.ui_manager.state_manager.snapshot:
                            self.ui_manager.state_manager.snapshot['arrow_states'] = {}
                        self.ui_manager.state_manager.snapshot['arrow_states'][button_num] = {
                            "state": "no_control",
                            "controls_disabled": True
                        }
                
                if color and hasattr(self.ui_manager, 'state_manager'):
                    if 'signal_colors' not in self.ui_manager.state_manager.snapshot:
                        self.ui_manager.state_manager.snapshot['signal_colors'] = {}
                    self.ui_manager.state_manager.snapshot['signal_colors'][obj_name] = color
                
                print(f"[WS] Состояние обновлено в StateManager: {key} = {value}")
            
            print(f"[WS] Вызов sync_device_state({obj_name}, {var_name}, {value})")
            self.ui_manager.sync_device_state(obj_name, var_name, value)
            print(f"[WS] sync_device_state выполнен")
            
            if var_name == "NoControl" and value == False:
                button_num = None
                if obj_name in ["1VK", "2VK", "4VK", "6VK"]:
                    button_num = obj_name[0]
                if button_num:
                    self.ui_manager._enable_arrow_controls(button_num)
            
            if color:
                print(f"[WS] Применяем цвет от сервера: {obj_name} -> {color}")
                self.ui_manager.apply_color_from_server(obj_name, color)
                
                if hasattr(self.ui_manager, 'state_manager'):
                    if 'signal_colors' not in self.ui_manager.state_manager.snapshot:
                        self.ui_manager.state_manager.snapshot['signal_colors'] = {}
                    self.ui_manager.state_manager.snapshot['signal_colors'][obj_name] = color
                    print(f"[WS] Цвет {obj_name}->{color} сохранён в StateManager")
        else:
            print(f"[WS] ОШИБКА: obj_name или var_name None!")
            
    def _on_ack(self, data: Dict):
        command = data.get("command")
        success = data.get("success")
        message = data.get("message")
        route_name = data.get("route")
        
        # ===== Пропускаем логи =====
        if route_name and route_name.startswith("LOG_"):
            print(f"[ACK] Пропускаем лог-маршрут {route_name}")
            return
        
        if not route_name and success and command == "set_route":
            match = re.search(r'маршрута\s+(\S+)', message)
            if match:
                route_name = match.group(1)
                print(f"[ACK] Извлечено имя маршрута из message: {route_name}")
        
        print(f"[ACK] command={command}, success={success}, route_name={route_name}")
        
        # ПРОПУСКАЕМ ЛОГИРОВАНИЕ "МАРШРУТ НЕ НАЙДЕН" 
        if "не найден" in message.lower() or "not found" in message.lower():
            print(f"[ACK] Пропускаем сообщение: {message}")
            return
        
        if command == "set_route":
            if success:
                logger.log(f"[CLIENT] МАРШРУТ {route_name} УСТАНОВЛЕН")
            else:
                logger.log(f"[CLIENT] ОШИБКА УСТАНОВКИ МАРШРУТА {route_name}: {message}")
        elif command == "release_route":
            if success:
                logger.log(f"[CLIENT] МАРШРУТ {route_name} СНЯТ")
            else:
                logger.log(f"[CLIENT] ОШИБКА СНЯТИЯ МАРШРУТА {route_name}: {message}")
        elif command == "call_method":
            if success:
                logger.log(f"[CLIENT] {message}")
            else:
                logger.log(f"[CLIENT] ОШИБКА: {message}")
        
        if success:
            print(f"[ACK] Команда '{command}' выполнена: {message}")
            self.ui_manager.show_notification(f"{message}", "success")
            
            if command == "set_route" and route_name and not route_name.startswith("LOG_"):
                print(f"[ACK] Подсветка маршрута {route_name} ЖЁЛТЫМ")
                self.ui_manager.highlight_route_by_name(route_name, "#FFD700")
                
                if hasattr(self.ui_manager, 'state_manager'):
                    if 'active_routes' not in self.ui_manager.state_manager.snapshot:
                        self.ui_manager.state_manager.snapshot['active_routes'] = []
                    if route_name not in self.ui_manager.state_manager.snapshot['active_routes']:
                        self.ui_manager.state_manager.snapshot['active_routes'].append(route_name)
                        print(f"[ACK] Маршрут {route_name} сохранён в StateManager")
            elif command == "set_route" and not route_name:
                print(f"[ACK] Нет имени маршрута для подсветки")
            
            if command == "release_route" and route_name:
                print(f"[ACK] Снятие подсветки маршрута {route_name}")
                self.ui_manager.clear_route_highlight_by_name(route_name)
                
                if hasattr(self.ui_manager, 'state_manager'):
                    if 'active_routes' in self.ui_manager.state_manager.snapshot:
                        if route_name in self.ui_manager.state_manager.snapshot['active_routes']:
                            self.ui_manager.state_manager.snapshot['active_routes'].remove(route_name)
                            print(f"[ACK] Маршрут {route_name} удалён из StateManager")
                
                if hasattr(self.ui_manager, 'full_route_system'):
                    for end_button in list(self.ui_manager.full_route_system.active_routes.keys()):
                        self.ui_manager.full_route_system.deactivate(end_button)
            
        else:
            print(f"[ACK] Ошибка команды '{command}': {message}")
            if "не найден" not in message.lower() and "not found" not in message.lower():
                clean_message = message.replace("[ERROR] ", "").replace("❌ ", "")
                self.ui_manager.show_notification(f"{clean_message}", "error")
            
            if "нет контроля" in message.lower():
                self.ui_manager.show_notification(
                    "Стрелка в состоянии 'Нет контроля'. Сначала выйдите из него (ПКМ -> 'Выйти из нет контроля')",
                    "warning"
                )
            
    def _on_connected(self):
        self.ui_manager.set_connection_status(True)
        self.ui_manager.set_ws_client(self)
        logger.log("[CLIENT] Подключено к серверу")
        messagebox.showinfo("Подключение", f"Подключено к серверу {self.url}")
        
        if hasattr(self.ui_manager, 'state_manager'):
            self.ui_manager.state_manager.set_server_running(True)
        
        if hasattr(self, '_flush_log_queue'):
            self._flush_log_queue()
        
    def _on_server_shutdown(self, data: Dict):
        print("[WS] Получен сигнал server_shutdown — сервер завершён штатно")
        logger.log("[CLIENT] Сервер завершил работу штатно")

        self._server_shutdown_received = True
        self._was_connected = False

        self.ui_manager._skip_next_save = True

        if hasattr(self.ui_manager, 'state_manager'):
            self.ui_manager.state_manager.clear_state()
            print("[WS] Файл состояния удалён (штатное завершение сервера)")
            logger.log("[CLIENT] Файл состояния удалён — следующий запуск с чистого листа")

        self.ui_manager.set_connection_status(False)
        self.ui_manager.show_notification("Сервер завершил работу", "error")

    def _on_disconnected(self):
        if self._server_shutdown_received:
            print("[WS] Отключение после server_shutdown — сохранение пропущено")
            self._server_shutdown_received = False
            if hasattr(self.ui_manager, 'state_manager'):
                self.ui_manager.state_manager.set_server_running(False)
            return

        if hasattr(self.ui_manager, 'state_manager'):
            self.ui_manager.state_manager.clear_state()
            print("[WS] Соединение потеряно — файл состояния удалён")

        self.ui_manager._skip_next_save = True

        self.ui_manager.set_connection_status(False)
        logger.log("[CLIENT] Соединение с сервером потеряно")
        self.ui_manager.show_notification("Соединение с сервером потеряно", "error")
        self.ui_manager.lock_ui()

        if hasattr(self.ui_manager, 'state_manager'):
            self.ui_manager.state_manager.set_server_running(False)
        
    async def _process_send_queue(self):
        while self.connected:
            try:
                message = await self.send_queue.get()
                if message is None:
                    break
                
                command = message.get("command", "unknown")
                route_name = message.get("route", "")
                
                # ЛОГИ - БЕЗ ЗАДЕРЖКИ 
                if command in ["set_route", "release_route"] and route_name and route_name.startswith("LOG_"):
                    await self._send_immediate(message)
                    self.send_queue.task_done()
                    continue
                
                # ДЛЯ ОСТАЛЬНЫХ КОМАНД - ЗАДЕРЖКА 
                if command in ["set_route", "release_route"] and route_name and not route_name.startswith("LOG_"):
                    # Отправляем лог о начале операции
                    log_msg = f"LOG_INFO_Начинаем {'установку' if command == 'set_route' else 'снятие'} маршрута {route_name}"
                    await self._send_immediate({"command": "set_route", "route": log_msg})
                    
                    print(f"[DELAY] Ожидание {self.command_delay} сек перед {command} {route_name}...")
                    await asyncio.sleep(self.command_delay)
                    
                    # Отправляем лог о выполнении
                    log_msg = f"LOG_INFO_Выполняем {'установку' if command == 'set_route' else 'снятие'} маршрута {route_name}"
                    await self._send_immediate({"command": "set_route", "route": log_msg})
                    
                    await asyncio.sleep(0.5)
                    
                elif command == "call_method":
                    device = message.get("device", "unknown")
                    method = message.get("method", "unknown")
                    
                    action_map = {
                        "MoveToPlus": "перевод стрелки в ПЛЮС",
                        "MoveToMinus": "перевод стрелки в МИНУС",
                        "setnocontrol": "установку 'Нет контроля'",
                        "OpenShunting": "открытие маневрового",
                        "OpenCallOn": "открытие пригласительного",
                        "CloseSignal": "закрытие сигнала",
                        "PressTrainRouteButton": "нажатие поездного",
                        "PressTrainCancelButton": "отмену поездного"
                    }
                    action_desc = action_map.get(method, method)
                    
                    log_msg = f"LOG_INFO_Начинаем {action_desc} на {device}"
                    await self._send_immediate({"command": "set_route", "route": log_msg})
                    
                    print(f"[DELAY] Ожидание {self.command_delay} сек перед {method} на {device}...")
                    await asyncio.sleep(self.command_delay)
                    
                    log_msg = f"LOG_INFO_Выполняем {action_desc} на {device}"
                    await self._send_immediate({"command": "set_route", "route": log_msg})
                    
                    await asyncio.sleep(0.5)
                
                # Отправляем основную команду
                await self._send_with_retry(message)
                self.send_queue.task_done()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Ошибка в очереди отправки: {e}")

    async def _send_immediate(self, message: Dict):
        try:
            if not self.websocket:
                return False
            message_json = json.dumps(message, ensure_ascii=False)
            await self.websocket.send(message_json)
            print(f"[SEND_IMMEDIATE] {message.get('command', 'unknown')} отправлен")
            return True
        except Exception as e:
            print(f"[SEND_IMMEDIATE] Ошибка: {e}")
            return False

    async def _send_with_retry(self, message: Dict, max_retries: int = 3):
        for attempt in range(max_retries):
            try:
                if not self.websocket:
                    await asyncio.sleep(0.3)
                    continue
                
                message_json = json.dumps(message, ensure_ascii=False)
                await self.websocket.send(message_json)
                
                cmd = message.get("command", "unknown")
                print(f"[SEND] {cmd} отправлен")
                return True
                
            except Exception as e:
                if attempt == max_retries - 1:
                    print(f"[SEND] Ошибка отправки: {e}")
                else:
                    await asyncio.sleep(0.5 * (attempt + 1))
        
        return False

    def send_command(self, command: str, **kwargs):
        if not WEBSOCKETS_AVAILABLE:
            self.ui_manager.show_notification("Модуль websockets не установлен", "error")
            return False
            
        message = {"command": command, **kwargs}
        
        if command == "set_route":
            logger.log(f"[CLIENT] ОТПРАВКА: УСТАНОВКА МАРШРУТА {kwargs.get('route')}")
        elif command == "release_route":
            logger.log(f"[CLIENT] ОТПРАВКА: СНЯТИЕ МАРШРУТА {kwargs.get('route')}")
        elif command == "call_method":
            device = kwargs.get('device')
            method = kwargs.get('method')
            action_map = {
                "MoveToPlus": "ПЕРЕВОД СТРЕЛКИ В ПЛЮС",
                "MoveToMinus": "ПЕРЕВОД СТРЕЛКИ В МИНУС",
                "setnocontrol": "УСТАНОВКА 'НЕТ КОНТРОЛЯ'",
                "OpenShunting": "ОТКРЫТИЕ МАНЕВРОВОГО",
                "OpenCallOn": "ОТКРЫТИЕ ПРИГЛАСИТЕЛЬНОГО",
                "CloseSignal": "ЗАКРЫТИЕ СИГНАЛА",
                "PressTrainRouteButton": "НАЖАТИЕ ПОЕЗДНОГО",
                "PressTrainCancelButton": "ОТМЕНА ПОЕЗДНОГО"
            }
            action = action_map.get(method, method)
            logger.log(f"[CLIENT] ОТПРАВКА: {action} на {device}")
        
        print(f"[SEND] В очередь: {command}")
        
        if not self.connected or not self.websocket:
            print(f"[SEND] Нет соединения, команда в очереди")
        
        if self.loop:
            asyncio.run_coroutine_threadsafe(
                self.send_queue.put(message),
                self.loop
            )
            return True
        
        return False
    
    def send_log(self, message: str, log_type: str = "info"):
        log_message = f"LOG_{log_type.upper()}_{message}"
        if len(log_message) > 100:
            log_message = log_message[:97] + "..."
        return self.send_command("set_route", route=log_message)
    
    def _flush_log_queue(self):
        if not hasattr(self, '_log_queue'):
            return
        
        queue = self._log_queue
        if queue:
            print(f"[WS] Отправка {len(queue)} накопленных логов...")
            for log_entry in queue:
                self.send_log(log_entry["message"], log_entry["type"])
            queue.clear()
        
    async def _send(self, message: Dict):
        await self.send_queue.put(message)
                
    def call_method(self, device: str, method: str):
        return self.send_command("call_method", device=device, method=method)
        
    def set_route(self, route_name: str):
        return self.send_command("set_route", route=route_name)
        
    def release_route(self, route_name: str):
        return self.send_command("release_route", route=route_name)
        
    def get_full_state(self):
        return self.send_command("get_full_state")
        
    def disconnect(self):
        if self.connected:
            print("[WS] Сохранение состояния при отключении...")
            if hasattr(self.ui_manager, 'state_manager'):
                self.ui_manager.state_manager.save_state(
                    self.ui_manager, 
                    server_was_running=True
                )
                print("[WS] Состояние сохранено")
        
        self.connected = False
        if self.websocket:
            asyncio.run_coroutine_threadsafe(
                self._close(),
                self.loop
            )
        if self.loop:
            self.loop.call_soon_threadsafe(self.loop.stop)
            
    async def _close(self):
        if self.websocket:
            try:
                await self.send_queue.put(None)
                
                if self._send_task:
                    await self._send_task
                
                await self.websocket.close()
            except:
                pass
            self.websocket = None