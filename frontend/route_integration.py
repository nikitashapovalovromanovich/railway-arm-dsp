# route_integration.py
from typing import Optional

# Таблица: route_id (prefix) → серверное имя маршрута
# Prefix берём по части до последнего "_<timestamp>"

# Маппинг по стабильному префиксу route_id
ROUTE_ID_TO_SERVER = {
    "FR_1_0":   "N_T1_lower",  # 1(МИНУС) → 1СП через Ч2
    "FR_1_1":   "N_T1_upper",  # 1(ПЛЮС)  → 1СП через Ч1
    "FR_2-4_2": "T1_T2",       # 4+,2+    → 2-4СП → 2Т
    "FR_2-4_3": None,          # локальный вариант (только подсветка)
    "FR_НАП_4": None,          # только подсветка главных путей
    "FR_6_5":   "T1_T3",       # 2-,6+    → 2-4СП → 3Т
    "FR_6_6":   "T1_depot",    # 2-,6-    → 6СП → депо
}

# Обратный маппинг: серверное имя → route_id prefix
SERVER_TO_ROUTE_ID = {v: k for k, v in ROUTE_ID_TO_SERVER.items() if v}

# Серверные имена маршрутов (для справки)
SERVER_ROUTES = list(SERVER_TO_ROUTE_ID.keys())

# Ключ - prefix route_id (до последнего _<timestamp>)

ROUTE_HUMAN_NAMES = {
    "FR_1_0":   "Н → М4  (через Ч2)",       # 1(МИНУС), elem(МИНУС)
    "FR_1_1":   "Н → М6  (через Ч1)",        # 1(ПЛЮС)
    "FR_2-4_2": "М6 → 1Т  (4+, 2+)",         # 4(ПЛЮС), 2(ПЛЮС)
    "FR_2-4_3": "М4 → 1Т  (2+, 4−)",         # 2(ПЛЮС), 4(МИНУС), elem(МИНУС)
    "FR_НАП_4": "НАП  (главные пути)",        # только пути, без стрелок
    "FR_6_5":   "1Т → 2Т  (2−, 6+)",         # 2(МИНУС), elem(МИНУС), 6(ПЛЮС)
    "FR_6_6":   "1Т → 3Т  (2−, 6−)",         # 2(МИНУС), elem(МИНУС), 6(МИНУС), elem(МИНУС)
}


def get_human_route_name(route_id: str) -> str:

    for prefix, name in ROUTE_HUMAN_NAMES.items():
        if route_id.startswith(prefix):
            return name
    return route_id


def get_server_route_name(route_id: str) -> Optional[str]:

    for prefix, server_name in ROUTE_ID_TO_SERVER.items():
        if route_id.startswith(prefix):
            return server_name
    return None

# Основной класс интеграции

class RouteIntegration:

    def __init__(self, ws_client=None):

        self.ws_client = ws_client
        # route_id → server_route_name для активных маршрутов
        self._active_server_routes: dict[str, str] = {}

    def set_ws_client(self, ws_client):
        # Установить WebSocket клиент после инициализации
        self.ws_client = ws_client

    # вызывается при активации маршрута во фронтенде 

    def on_route_activated(self, route_id: str) -> bool:

        server_name = get_server_route_name(route_id)

        if server_name is None:
            # Не логируем "не найден"
            return False

        if not self.ws_client:
            print(f"[RouteIntegration] ws_client не подключён — set_route '{server_name}' не отправлен")
            return False

        print(f"[RouteIntegration] → set_route '{server_name}' (из {route_id})")
        success = self.ws_client.send_command("set_route", route=server_name)

        if success:
            self._active_server_routes[route_id] = server_name

        return success

    # вызывается при деактивации маршрута во фронтенде

    def on_route_deactivated(self, route_id: str) -> bool:
        
        # Отправляет release_route на сервер.
        
        server_name = self._active_server_routes.pop(
            route_id, get_server_route_name(route_id)
        )

        if server_name is None:
            return False

        if not self.ws_client:
            print(f"[RouteIntegration] ws_client не подключён — release_route '{server_name}' не отправлен")
            return False

        print(f"[RouteIntegration] → release_route '{server_name}' (из {route_id})")
        return self.ws_client.send_command("release_route", route=server_name)

    # синхронизация состояния от сервера 

    def on_server_state_update(self, obj: str, variable: str, value,
                                ui_manager=None) -> bool:

        if ui_manager is None:
            return False

        handled = False

        # Стрелки: обновляем визуальное состояние
        if obj in ("1VK", "2VK", "4VK", "6VK"):
            handled = self._update_switch_visual(obj, variable, value, ui_manager)

        # Светофоры: обновляем цвет
        elif obj in ("N", "CH1", "CH2", "M1", "M2", "M4", "M6", "M8", "M10"):
            handled = self._update_signal_visual(obj, variable, value, ui_manager)

        # Секции: обновляем занятость
        elif obj in ("1SP", "2-4SP", "6SP"):
            handled = self._update_section_visual(obj, variable, value, ui_manager)

        return handled

    # внутренние методы обновления визуала 

    def _update_switch_visual(self, switch_id: str, variable: str,
                               value, ui_manager) -> bool:
 
        # Маппинг серверный ID → имя стрелки в arrow_bindings
        sw_name_map = {"1VK": "1", "2VK": "2", "4VK": "4", "6VK": "6"}
        arrow_name = sw_name_map.get(switch_id)
        if not arrow_name:
            return False

        arrow_idx = getattr(ui_manager, 'arrow_bindings', {}).get(arrow_name)
        if arrow_idx is None:
            return False

        from config import elements
        if arrow_idx >= len(elements):
            return False

        element = elements[arrow_idx]

        if variable == "IsMoving" and value:
            # Стрелка в движении, показываем промежуточное состояние (серый)
            self._set_element_color(element, "#888888", ui_manager.canvas)
            print(f"[RouteIntegration] {switch_id}: в движении")

        elif variable in ("SensorPlus", "SensorMinus"):
            # Стрелка остановилась, синхронизируем состояние через arrow_states
            if hasattr(ui_manager, 'arrow_states'):
                if variable == "SensorPlus" and value:
                    ui_manager.arrow_states[arrow_name] = {"state": "plus"}
                    ui_manager._apply_arrow_visual(arrow_name, "plus")
                elif variable == "SensorMinus" and value:
                    ui_manager.arrow_states[arrow_name] = {"state": "minus"}
                    ui_manager._apply_arrow_visual(arrow_name, "minus")
            print(f"[RouteIntegration] {switch_id}: {variable}={value}")

        elif variable == "IsLocked":
            # Визуально обозначить блокировку (опционально)
            print(f"[RouteIntegration] {switch_id}: заблокирована={value}")

        return True

    def _update_signal_visual(self, signal_id: str, variable: str,
                               value, ui_manager) -> bool:

        # Маппинг серверный ID → имя в bindings фронтенда
        # Проездные: N→"Н", CH1→"Ч1", CH2→"Ч2"
        # Маневровые: M1→"М1" и т.д.
        server_to_ui = {
            "N": "Н", "CH1": "Ч1", "CH2": "Ч2",
            "M1": "М1", "M2": "М2", "M4": "М4",
            "M6": "М6", "M8": "М8", "M10": "М10"
        }
        ui_name = server_to_ui.get(signal_id, signal_id)

        # Делегируем UIManager, он уже умеет обновлять цвета сигналов
        if hasattr(ui_manager, 'sync_device_state'):
            ui_manager.sync_device_state(signal_id, variable, value)
            return True

        return False

    def _update_section_visual(self, section_id: str, variable: str,
                                value, ui_manager) -> bool:

        # Маппинг серверный ID → имя секции
        section_name_map = {
            "1SP":   "1 СП",
            "2-4SP": "2-4 СП",
            "6SP":   "6 СП",
        }
        section_name = section_name_map.get(section_id)
        if not section_name:
            return False

        if hasattr(ui_manager, 'sync_device_state'):
            ui_manager.sync_device_state(section_id, variable, value)
            return True

        return False

    @staticmethod
    def _set_element_color(element, color: str, canvas):
        # Устанавливает цвет основной линии элемента
        if not canvas:
            return
        if hasattr(element, 'line_ids') and len(element.line_ids) >= 2:
            try:
                canvas.itemconfig(element.line_ids[1], fill=color)
            except Exception:
                pass