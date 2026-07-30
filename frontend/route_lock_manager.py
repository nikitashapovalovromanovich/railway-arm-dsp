from typing import List, Dict, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class LockInfo:
    
    route_id: str
    route_name: str
    group_id: str
    locked_switches: List[str]
    timestamp: datetime = field(default_factory=datetime.now)

class RouteLockManager:
    
    def __init__(self, ui_manager):
        self.ui_manager = ui_manager
        self.active_lock: Optional[LockInfo] = None
        self.active_route_id: Optional[str] = None
        self.active_group_id: Optional[str] = None
        self.active_route = None
        
        # Группы маршрутов
        self.route_groups: Dict[str, str] = {
            # Группа 1: 2-4СП (главный путь)
            "FR_1_1": "GROUP_2-4_MAIN",
            "FR_2-4_2": "GROUP_2-4_MAIN",
            "FR_M4_M2": "GROUP_2-4_MAIN",
            "FR_M6_M2": "GROUP_2-4_MAIN",
            
            # Группа 2: 2-4СП (обход)
            "FR_1_0": "GROUP_2-4_BYPASS",
            "FR_2-4_3": "GROUP_2-4_BYPASS",
            
            # Группа 3: 6СП → 2Т
            "FR_6_5": "GROUP_6_2T",
            "FR_M8_M2": "GROUP_6_2T",
            
            # Группа 4: 6СП → 3Т
            "FR_6_6": "GROUP_6_3T",
            "FR_M10_M2": "GROUP_6_3T",
            
            # Группа 5: М1 → Н
            "FR_M1_N": "GROUP_M1_N",
        }
        
        # Конфликты между группами
        self.group_conflicts: Dict[str, Set[str]] = {
            "GROUP_2-4_MAIN": {"GROUP_2-4_BYPASS", "GROUP_6_2T", "GROUP_6_3T"},
            "GROUP_2-4_BYPASS": {"GROUP_2-4_MAIN", "GROUP_6_2T", "GROUP_6_3T"},
            "GROUP_6_2T": {"GROUP_2-4_MAIN", "GROUP_2-4_BYPASS", "GROUP_6_3T"},
            "GROUP_6_3T": {"GROUP_2-4_MAIN", "GROUP_2-4_BYPASS", "GROUP_6_2T"},
            "GROUP_M1_N": {"GROUP_2-4_MAIN", "GROUP_2-4_BYPASS"},
        }
        
        # Какие стрелки использует каждая группа
        self.group_switches: Dict[str, List[str]] = {
            "GROUP_2-4_MAIN": ["1", "2", "4"],
            "GROUP_2-4_BYPASS": ["1", "2", "4"],
            "GROUP_6_2T": ["2", "6"],
            "GROUP_6_3T": ["2", "6"],
            "GROUP_M1_N": ["1"],
        }
        
        # Названия групп для пользователя
        self.group_display_names = {
            "GROUP_2-4_MAIN": "Главный путь (2-4СП)",
            "GROUP_2-4_BYPASS": "Обходной путь (2-4СП)",
            "GROUP_6_2T": "Путь на 2Т (6СП)",
            "GROUP_6_3T": "Путь на 3Т (6СП)",
            "GROUP_M1_N": "М1 → Н",
        }
        
        # Маппинг route_id → название для пользователя
        self.route_display_names = {
            "FR_1_1": "Н → Ч1",
            "FR_1_0": "Н → Ч2",
            "FR_2-4_2": "М2 → М6",
            "FR_2-4_3": "М2 → М4",
            "FR_6_5": "М2 → М8",
            "FR_6_6": "М2 → М10",
            "FR_M4_M2": "М4 → М2",
            "FR_M6_M2": "М6 → М2",
            "FR_M8_M2": "М8 → М2",
            "FR_M10_M2": "М10 → М2",
            "FR_M1_N": "М1 → Н",
        }
        
        # Какие стрелки использует каждый маршрут (для fallback проверки)
        self.route_switches: Dict[str, List[str]] = {
            "FR_1_1": ["1"],
            "FR_1_0": ["1"],
            "FR_2-4_2": ["4", "2"],
            "FR_2-4_3": ["2", "4"],
            "FR_6_5": ["2", "6"],
            "FR_6_6": ["2", "6"],
            "FR_M4_M2": ["2", "4"],
            "FR_M6_M2": ["4", "2"],
            "FR_M8_M2": ["2", "6"],
            "FR_M10_M2": ["2", "6"],
            "FR_M1_N": ["1"],
        }
        
        # Обратный маппинг: стрелка → маршруты (для fallback проверки)
        self.switch_to_routes: Dict[str, Set[str]] = {}
        for route_id, switches in self.route_switches.items():
            for sw in switches:
                if sw not in self.switch_to_routes:
                    self.switch_to_routes[sw] = set()
                self.switch_to_routes[sw].add(route_id)
    
    def get_route_group(self, route_id: str) -> Optional[str]:
        
        for prefix, group in self.route_groups.items():
            if route_id.startswith(prefix):
                return group
        return None
    
    def can_activate_route(self, route_id: str) -> tuple[bool, str]:

        # Если нет активного маршрута - можно
        if self.active_route_id is None:
            return True, ""
        
        # Если это тот же маршрут
        if self.active_route_id == route_id:
            return True, "Маршрут уже активен"
        
        # Проверка по группам
        new_group = self.get_route_group(route_id)
        active_group = self.active_group_id
        
        if new_group is None:
            print(f"[RouteLockManager] Маршрут {route_id} не принадлежит ни одной группе!")
            return self._check_by_switches(route_id)
        
        # Если группы разные, проверяем конфликты групп
        if active_group and new_group != active_group:
            if new_group in self.group_conflicts.get(active_group, set()):
                return False, f"Маршрут конфликтует с активным маршрутом из группы '{self.group_display_names.get(active_group, active_group)}'"
            
            new_switches = set(self.group_switches.get(new_group, []))
            active_switches = set(self.group_switches.get(active_group, []))
            common = new_switches & active_switches
            if common:
                return False, f"Маршрут использует заблокированные стрелки: {', '.join(common)}"
        
        return True, ""
    
    def _check_by_switches(self, route_id: str) -> tuple[bool, str]:
        
        my_switches = set(self.route_switches.get(route_id, []))
        active_switches = set(self.route_switches.get(self.active_route_id, []))
        common = my_switches & active_switches
        
        if common:
            return False, f"Маршрут использует заблокированные стрелки: {', '.join(common)}"
        return True, ""
    
    def can_translate_switch(self, arrow_number: str) -> tuple[bool, str]:

        if self.active_route_id is None:
            return True, ""
        
        if self.active_group_id:
            switches = set(self.group_switches.get(self.active_group_id, []))
            if arrow_number in switches:
                group_name = self.group_display_names.get(self.active_group_id, self.active_group_id)
                reason = f"Стрелка {arrow_number} заблокирована маршрутом группы '{group_name}'"
                self._log(reason, "error")
                return False, reason
        
        if arrow_number in self.switch_to_routes:
            if self.active_route_id in self.switch_to_routes[arrow_number]:
                reason = f"Стрелка {arrow_number} заблокирована маршрутом {self.get_route_display_name(self.active_route_id)}"
                self._log(reason, "error")
                return False, reason
        
        return True, ""
    
    def is_switch_locked(self, arrow_number: str) -> bool:
      
        if self.active_lock is None:
            return False
        return arrow_number in self.active_lock.locked_switches
    
    def activate_route(self, route, route_id: str) -> bool:

        if not route:
            return False
        
        can_activate, reason = self.can_activate_route(route_id)
        if not can_activate:
            self._log(f"НЕЛЬЗЯ активировать: {reason}", "error")
            return False
        
        new_group = self.get_route_group(route_id)
        if self.active_route_id is not None:
            if new_group != self.active_group_id:
                self._log(f"Смена группы: {self.group_display_names.get(self.active_group_id, '?')} → {self.group_display_names.get(new_group, '?')}", "info")
                self.deactivate_current()
        
        if new_group:
            switches = self.group_switches.get(new_group, [])
        else:
            switches = self.route_switches.get(route_id, [])
        
        self.active_lock = LockInfo(
            route_id=route_id,
            route_name=route.name,
            group_id=new_group or "",
            locked_switches=switches.copy()
        )
        self.active_route_id = route_id
        self.active_group_id = new_group
        self.active_route = route
        
        # Блокируем стрелки
        for arrow_number in switches:
            if arrow_number in self.ui_manager.arrow_states:
                self.ui_manager.arrow_states[arrow_number]["controls_disabled"] = True
                self.ui_manager.update_rect_indicator_color(arrow_number)
        
        switches_str = ", ".join(switches) if switches else "нет"
        group_str = self.group_display_names.get(new_group, new_group) if new_group else "без группы"
        self._log(f"МАРШРУТ АКТИВИРОВАН: {route.name} | Группа: {group_str} | Заблокированы стрелки: {switches_str}", "route")
        return True
    
    def restore_lock(self, route_id: str, route_name: str, group_id: str, locked_switches: List[str]) -> bool:

        # Находим маршрут в full_route_system
        route = None
        if hasattr(self.ui_manager, 'full_route_system'):
            for r in self.ui_manager.full_route_system.routes:
                if r.route_id == route_id:
                    route = r
                    break
        
        if not route:
            print(f"[RouteLockManager] Маршрут {route_id} не найден для восстановления блокировки")
            return False
        
        self.active_lock = LockInfo(
            route_id=route_id,
            route_name=route_name,
            group_id=group_id,
            locked_switches=locked_switches.copy()
        )
        self.active_route_id = route_id
        self.active_group_id = group_id
        self.active_route = route
        
        # Блокируем стрелки
        for arrow_number in locked_switches:
            if arrow_number in self.ui_manager.arrow_states:
                self.ui_manager.arrow_states[arrow_number]["controls_disabled"] = True
                self.ui_manager.update_rect_indicator_color(arrow_number)
        
        group_str = self.group_display_names.get(group_id, group_id) if group_id else "без группы"
        switches_str = ", ".join(locked_switches) if locked_switches else "нет"
        self._log(f"БЛОКИРОВКА ВОССТАНОВЛЕНА: {route_name} | Группа: {group_str} | Заблокированы стрелки: {switches_str}", "route")
        return True
    
    def deactivate_current(self) -> bool:

        if self.active_route_id is None:
            return False
        
        route_name = self.active_route.name if self.active_route else self.active_route_id
        group_str = self.group_display_names.get(self.active_group_id, self.active_group_id) if self.active_group_id else "без группы"
        
        # Разблокируем стрелки
        if self.active_lock:
            for arrow_number in self.active_lock.locked_switches:
                if arrow_number in self.ui_manager.arrow_states:
                    self.ui_manager.arrow_states[arrow_number]["controls_disabled"] = False
                    self.ui_manager.update_rect_indicator_color(arrow_number)
        
        self.active_lock = None
        self.active_route_id = None
        self.active_group_id = None
        self.active_route = None
        
        self._log(f"МАРШРУТ СНЯТ: {route_name} (группа: {group_str})", "route")
        return True
    
    def get_route_display_name(self, route_id: str) -> str:
       
        for prefix, name in self.route_display_names.items():
            if route_id.startswith(prefix):
                return name
        return route_id
    
    def get_active_route_info(self) -> Optional[str]:
      
        if self.active_route_id is None:
            return None
        group_str = self.group_display_names.get(self.active_group_id, self.active_group_id) if self.active_group_id else "без группы"
        switches_str = ", ".join(self.active_lock.locked_switches) if self.active_lock else "нет"
        return f"{self.get_route_display_name(self.active_route_id)} (группа: {group_str}, стрелки: {switches_str})"
    
    def _log(self, message: str, log_type: str = "info"):

        clean_message = message.replace("❌ ", "").replace("🔒 ", "").replace("🔓 ", "").replace("⚠️ ", "")
        print(f"[RouteLockManager] {clean_message}")
        
        from logger import logger
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{timestamp}] [LOCK] {clean_message}"
        logger.log(log_msg)
        
        if self.ui_manager:
            self.ui_manager.show_notification(clean_message, log_type)
            
            if hasattr(self.ui_manager, 'ws_client') and self.ui_manager.ws_client:
                ws = self.ui_manager.ws_client
                log_prefix = "LOG_ERROR_" if log_type == "error" else "LOG_INFO_"
                log_message = f"{log_prefix}БЛОКИРОВКА: {clean_message[:80]}"
                
                if hasattr(ws, '_send_immediate') and hasattr(ws, 'loop'):
                    try:
                        import asyncio
                        asyncio.run_coroutine_threadsafe(
                            ws._send_immediate({"command": "set_route", "route": log_message}),
                            ws.loop
                        )
                    except Exception as e:
                        print(f"[RouteLockManager] Ошибка отправки немедленного лога: {e}")
                else:
                    ws.send_command("set_route", route=log_message)