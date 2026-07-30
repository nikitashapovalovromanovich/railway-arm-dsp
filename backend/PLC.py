import random
import asyncio
from logger import logger

class Device:
    def __init__(self, device_id: str):
        self.id = device_id

    def update(self):
       
        pass


class RailwaySwitch(Device):
    def __init__(self, device_id: str, movement_time=None):
        super().__init__(device_id)

        self.SensorPlus = False
        self.SensorMinus = True
        self.IsMoving = False
        self.NoControl = False

        if movement_time is None:
            self.MovementTime = random.choice([
                3.5,
                4.0
            ])
        else:
            self.MovementTime = movement_time

        # связи
        self.plus_device = None
        self.minus_device = None
        self.plc = None

        self.IsLocked = False
        self.IsOccupied = False  # если на стрелке поезд

    async def MoveToPlus(self):

        if not self.plc:
            return False, "PLC не подключен"

        return await self.plc.set_switch_position(
            self,
            "plus"
        )

    async def MoveToMinus(self):

        if not self.plc:
            return False, "PLC не подключен"

        return await self.plc.set_switch_position(
            self,
            "minus"
        )

    def setnocontrol(self):
        if not self.plc:
            return False, "PLC не подключен"

        if not self.IsMoving:
            if self.NoControl:
                self.NoControl = False
                return True, f"{self.id} снята с состояния 'нет контроля'"
            else:
                self.NoControl = True
                return True, f"{self.id} переведена в состояние 'нет контроля'"



    def update(self):
        # пока логика минимальная
        pass


class RouteSection(Device):
    def __init__(self, device_id: str):
        super().__init__(device_id)

        self.IsOccupied = False
        self.IsLocked = False
        self.IsSelectedForRelease = False

        # связь
        self.next_devices = []
        # память
        self.prev_occupied = False

    def SelectForRelease(self):
        self.IsSelectedForRelease = True
        return True

    def CancelSelection(self):
        self.IsSelectedForRelease = False
        return True

    def update(self):
        pass



class ExitSignal(Device):
    def __init__(self, device_id: str):
        super().__init__(device_id)

        self.IsStop = True
        self.IsOpen = False
        self.IsRouteSelected = False

        self.SignalDelay = 0.5

        # связь
        self.route_section = None

    def PressTrainRouteButton(self):
        self.IsRouteSelected = True
        logger.log(f"P[INFO]{self.id} открыт")
        return True, "Успех"

    def PressTrainCancelButton(self):
        self.IsRouteSelected = False
        logger.log(f"P[INFO]{self.id} закрыт")
        return True, "УспеХ"

    async def OpenByRoute(self):
        logger.log(
            f"P[INFO]{self.id} открывается "
            f"({self.SignalDelay} сек)"
        )

        await asyncio.sleep(self.SignalDelay)

        self.IsOpen = True
        self.IsStop = False

        return True, f"{self.id} открыт маршрутом"

    async def CloseByRoute(self):
        print(
            f"P[INFO]{self.id} закрывается "
            f"({self.SignalDelay} сек)"
        )

        await asyncio.sleep(self.SignalDelay)

        self.IsOpen = False
        self.IsStop = True

        return True, f"{self.id} закрыт"

    def update(self):
        return True

class ManeuverSignal(Device):
    def __init__(self, device_id: str):
        super().__init__(device_id)

        self.IsOpen = False
        self.IsLocked = False

        self.IsShuntingActive = False
        self.IsCallOnActive = False
        self.WhiteActive = False
        self.BlueActive = False

        self.SignalDelay = 0.5

        self.section = None

    async def OpenShunting(self):

        if self.IsLocked:
            logger.log(f"P[WARNING]{self.id} заблокирован")
            return False, f"{self.id} заблокирован"

        logger.log(
            f"P[INFO]{self.id} открывает маневровый "
            f"({self.SignalDelay} сек)"
        )

        await asyncio.sleep(self.SignalDelay)

        self.IsShuntingActive = True
        self.IsCallOnActive = False
        self.IsOpen = True
        self.WhiteActive = True
        self.BlueActive = False

        return True, f"{self.id} маневровый открыт"

    async def OpenCallOn(self):

        if self.IsLocked:
            logger.log(f"P[WARNING]{self.id} заблокирован")
            return False, f"{self.id} заблокирован"

        logger.log(
            f"P[INFO]{self.id} открывает пригласительный "
            f"({self.SignalDelay} сек)"
        )

        await asyncio.sleep(self.SignalDelay)

        self.IsCallOnActive = True
        self.IsShuntingActive = False
        self.IsOpen = True
        self.WhiteActive = False
        self.BlueActive = True

        return True, f"{self.id} пригласительный сигнал"

    async def CloseSignal(self):

        logger.log(
            f"P[INFO]{self.id} закрывается "
            f"({self.SignalDelay} сек)"
        )

        await asyncio.sleep(self.SignalDelay)

        self.IsOpen = False
        self.IsShuntingActive = False
        self.IsCallOnActive = False
        self.WhiteActive = False
        self.BlueActive = False

        return True, f"{self.id} закрыт"


class Route:
    def __init__(self, name, sections, switches, signal, exit_signal=None, maneuver_signals=None):
        self.name = name

        # какие участки входят в маршрут
        self.sections = sections  # [T1, T2, ...]

        # какие стрелки и в каком положении
        self.switches = switches  # {switch: "plus"/"minus"}

        # какой сигнал открываем
        self.signal = signal  # входной (N)
        self.exit_signal = exit_signal  # CH1 / CH2 (опционально)

        self.maneuver_signals = maneuver_signals or []
        self.is_active = False
        self.conflicting_routes = []
        self.was_occupied_once = False



class PLC:
    def __init__(self):
        self.devices = {}
        self.routes = {}

    def add_device(self, device: Device):
        self.devices[device.id] = device

    def get_device(self, device_id: str):
        return self.devices.get(device_id)

    def add_route(self, route):
        self.routes[route.name] = route

    def log(self, message: str):

        print(f"[LOG] {message}")
        return True, f"Лог принят: {message}"

    async def _process_route(self, route):
        
        # 3. Установка стрелок

        for switch, position in route.switches.items():
            success, msg = await self.set_switch_position(switch, position)
            if not success:
                return False, msg

        
        # 4. Блокировка маршрута
        
        for section in route.sections:
            logger.log(f"P[INFO] {section} заблокирован")
            section.IsLocked = True

        for switch in route.switches:
            logger.log(f"P[INFO] {switch} заблокирована")
            switch.IsLocked = True

        
        # 5. Открытие сигнала
        
        route.is_active = True
        route.was_occupied_once = True


        #  открытие сигналов 

        # входной сигнал (только если поездной)
        if isinstance(route.signal, ExitSignal):
            ok, msg = await route.signal.OpenByRoute()
            if not ok:
                return False, msg

        # входной сигнал (только если поездной)
        if isinstance(route.signal, ManeuverSignal):
            ok, msg = await route.signal.OpenCallOn()
            if not ok:
                return False, msg


        # выходной сигнал (если есть)
        if route.exit_signal:
            ok, msg = await route.exit_signal.OpenByRoute()
            if not ok:
                return False, msg

        # блокировка маневровых сигналов
        for m_signal in route.maneuver_signals:
            # если был включён — выключаем
            if m_signal.IsOpen:
                m_signal.CloseSignal()

            # затем блокируем
            logger.log(f"P[INFO] {m_signal} заблокирован")
            m_signal.IsLocked = True

        logger.log(f"[INFO]Маршрут {route.name} установлен")

        return True, f"Маршрут {route.name} установлен"

    def set_route(self, route_name: str):
        # Проверяем, является ли это логом с префиксом LOG_
        if route_name.startswith("LOG_"):
            # Убираем префикс "LOG_" и выводим как лог
            log_message = route_name[4:]  # Убираем "LOG_"
            print(f"[LOG] {log_message}")
            return True, f"Лог принят: {log_message}"

        route = self.routes.get(route_name)

        print(f"PLC routes: {list(self.routes.keys())}")
        print(f"Trying to set: {route_name}")

        
        # Проверка существования
        
        if not route:

            # logger.log("[WARNING]Маршрут не найден")
            return False, ""

        
        # Проверка конфликтов
        
        if not self.check_route_conflicts(route):
            logger.log("[WARNING] Конфликт маршрутов")
            return False, "Конфликт маршрутов"

        
        # Проверка занятости
        
        for section in route.sections:
            if section.IsOccupied:
                logger.log(f"[WARNING]Участок {section.id} занят")
                return False, f"Участок {section.id} занят"

        
        # Проверка блокировок
     
        for section in route.sections:
            if section.IsLocked:
                logger.log(f"[WARNING]Участок {section.id} уже заблокирован")
                return False, f"Участок {section.id} уже заблокирован"



        # запуск фонового процесса
        asyncio.create_task(
            self._process_route(route)
        )

        logger.log(f"[INFO] Установка маршрута {route.name} начата")
        return True, f"Установка маршрута {route.name} начата"

    async def release_route(self, route_name: str):
        route = self.routes.get(route_name)

        if not route:
            # Не логируем "маршрут не найден"
            # logger.log("[WARNING] Маршрут не найден")
            return False, ""

        if not route.is_active:
            logger.log("[WARNING] Маршрут не активен")
            return False, "Маршрут не найден"

        # 1. Проверка (можно ли снять)
    
        for section in route.sections:
            if section.IsOccupied:
                logger.log(f"[WARNING] Нельзя снять — участок {section.id} занят")
                return False, f"Нельзя снять — участок {section.id} занят"

        
        # 2. Снятие блокировок

        for section in route.sections:
            logger.log(f"P[INFO] {section} разблокирован")
            section.IsLocked = False

        for switch in route.switches:
            logger.log(f"P[INFO] {switch} разблокирована")
            switch.IsLocked = False
        
        # 3. Закрытие сигнала

        # закрытие сигналов 
        if isinstance(route.signal, ExitSignal):
            await route.signal.CloseByRoute()

        if isinstance(route.signal, ManeuverSignal):
            await route.signal.CloseSignal()

        if route.exit_signal:

            if isinstance(route.exit_signal, ExitSignal):
                await route.exit_signal.CloseByRoute()

            elif isinstance(route.exit_signal, ManeuverSignal):
                await route.exit_signal.CloseSignal()

        route.is_active = False
        route.was_occupied_once = False

        # разблокировка маневровых
        for m_signal in route.maneuver_signals:
            m_signal.IsLocked = False

        logger.log(f"P[INFO] Маршрут {route.name} снят")
        return True, f"Маршрут {route.name} снят"

    def check_route_conflicts(self, route: Route):
        for conflict_name in route.conflicting_routes:
            conflict_route = self.routes.get(conflict_name)

            if conflict_route and conflict_route.is_active:
                logger.log(f"[WARNING] Конфликт с маршрутом {conflict_name}")
                return False

        return True

    async def set_switch_position(self, switch, position):

        # 1. Проверка блокировки
        if switch.IsLocked:
            logger.log(f"[INFO]Стрелка {switch.id} заблокирована")
            return False, f"Стрелка {switch.id} заблокирована"

      
        # 2. Проверка занятости
       
        if switch.IsOccupied:
            logger.log(f"Стрелка {switch.id} занята поездом")
            return False, f"Стрелка {switch.id} занята поездом"


        if switch.NoControl:
            logger.log(f"Стрелка {switch.id} в состоянии 'нет контроля'")
            return False, f"Стрелка {switch.id} в состоянии 'нет контроля'"

      
        # 3. Проверка текущего положения
       
        if position == "plus" and switch.SensorPlus:
            return True, f"Стрелка {switch.id} уже в положении plus"

        if position == "minus" and switch.SensorMinus:
            return True, f"Стрелка {switch.id} уже в положении minus"

       
        # 4. Проверка движения
        
        if switch.IsMoving:
            return False, f"Стрелка {switch.id} уже переводится"

       
        # 5. Начало перевода
        
        switch.IsMoving = True

        logger.log(f"P[INFO]Стрелка {switch.id} начала перевод ")

        # UI увидит IsMoving=True
        await asyncio.sleep(switch.MovementTime)

        # 6. Завершение перевода
        
        if position == "plus":
            switch.SensorPlus = True
            switch.SensorMinus = False
        else:
            switch.SensorPlus = False
            switch.SensorMinus = True

        switch.IsMoving = False

        logger.log(f"P[INFO]Стрелка {switch.id} переведена в {position} ({switch.MovementTime} сек)")

        return True, f"Стрелка {switch.id} переведена в {position}"

    def update_track_release(self):
        for route in self.routes.values():
            if not route.is_active:
                continue

            all_free = True

            for section in route.sections:
                if section.IsOccupied:
                    route.was_occupied_once = True
                if section.prev_occupied and not section.IsOccupied:
                    section.IsLocked = False
                    logger.log(f"[AUTO][INFO] {section.id} освобождён")

                if section.IsOccupied:
                    all_free = False


            # снимаем ТОЛЬКО если поезд был
            if all_free and not route.was_occupied_once:
                self.release_route(route.name)
                route.was_occupied_once = False
                logger.log("[AUTO][INFO] Снят автоматически")

            # обновляем состояние
            for section in route.sections:
                section.prev_occupied = section.IsOccupied

    def update_signals(self):
        for route in self.routes.values():
            if not route.is_active:
                continue

            for section in route.sections:
                if section.IsOccupied:
                    route.signal.IsOpen = False
                    logger.log(f"[WARNING] Сигнал {route.signal.id} закрыт (занятие)")
                    break

    async def open_shunting_signal(self, signal_id: str):
        signal = self.devices.get(signal_id)

        if not signal:
            return False, "Сигнал не найден"

        # запрет при маршруте
        if any(route.is_active for route in self.routes.values()):
            logger.log("[WARNING] Активен маршрут")
            return False, "Есть активный маршрут"

        # проверка занятости
        if signal.section and signal.section.IsOccupied:
            logger.log("[WARNING] Участок занят")
            return False, "Участок занят"

        return await signal.OpenShunting()

    async def open_call_on_signal(self, signal_id: str):
        signal = self.devices.get(signal_id)

        if not signal:
            return False, "Сигнал не найден"

        # можно даже при занятом участке
        return await signal.OpenCallOn()

    async def close_signal(self, signal_id: str):
        signal = self.devices.get(signal_id)

        if not signal:
            return False, "Сигнал не найден"

        return await signal.CloseSignal()

    def update(self):
        self.update_signals()
        self.update_track_release()
        for device in self.devices.values():
            device.update()



def create_test_scheme():
    plc = PLC()

    # создаём объекты
    sw1 = RailwaySwitch("SW1", movement_time=2.0)

    t1 = RouteSection("T1")
    t2 = RouteSection("T2")
    t3 = RouteSection("T3")

    s1 = ExitSignal("S1")
    s2 = ExitSignal("S2")
    s3 = ExitSignal("S3")

    # связываем
    sw1.plus_section = t2
    sw1.minus_section = t3

    t1.next_switch = sw1

    s1.route_section = t1
    s2.route_section = t2
    s3.route_section = t3

    # добавляем в PLC
    for d in [sw1, t1, t2, t3, s1, s2, s3]:
        plc.add_device(d)

    return plc

def create_station():
    plc = PLC()

    # стрелки 
    sw1 = RailwaySwitch("1VK")
    sw4 = RailwaySwitch("4VK")
    sw2 = RailwaySwitch("2VK")
    sw6 = RailwaySwitch("6VK")

    # привязка PLC
    for sw in [sw1, sw4, sw2, sw6]:
        sw.plc = plc

    # сигналы 
    N = ExitSignal("N")
    CH1 = ExitSignal("CH1")
    CH2 = ExitSignal("CH2")

    M1 = ManeuverSignal("M1")
    M2 = ManeuverSignal("M2")
    M4 = ManeuverSignal("M4")
    M6 = ManeuverSignal("M6")
    M8 = ManeuverSignal("M8")
    M10 = ManeuverSignal("M10")

    # участки 
    T1 = RouteSection("T1")
    T2 = RouteSection("T2")
    T3 = RouteSection("T3")

    sap = RouteSection("SAP")
    nap = RouteSection("NAP")
    ts1 = RouteSection("TS1")
    ts2 = RouteSection("TS2")
    ts3 = RouteSection("TS3")

    # СВЯЗИ

    # Н → М1
    N.route_section = None
    M1.route_section = None

    # М1 → 1ВК
    sw1.minus_device = CH2  # в обход
    sw1.plus_device = CH1   # по главной

    # Ч2 → М4 → обратно в 1ВК/4ВК
    CH2.route_section = None
    M4.route_section = None

    # Ч1 → М6
    CH1.route_section = None
    M6.route_section = None

    # М6 → 4ВК
    sw4.plus_device = sw2   # дальше по главной
    sw4.minus_device = M4   # в обходную линию

    # 2ВК → депо или дальше
    sw2.plus_device = M2    # к Т1
    sw2.minus_device = sw6  # в депо

    # 6ВК → 2Т / 3Т
    sw6.plus_device = M8
    sw6.minus_device = M10

    # конечные точки
    M2.route_section = T1
    M8.route_section = T2
    M10.route_section = T3

    # Добавление в PLC

    for d in [
        sw1, sw4, sw2, sw6,
        N, CH1, CH2,
        M1, M2, M4, M6, M8, M10,
        T1, T2, T3, sap, nap, ts1, ts2, ts3
    ]:
        plc.add_device(d)

        # СОЗДАНИЕ МАРШРУТА
       

    route_N_CH2 = Route(
        name="N_CH2",
        exit_signal=CH2,
        sections=[nap, sap],
        switches={
            sw1: "minus",
        },
        signal=N,
        maneuver_signals=[M1]
    )

    route_N_CH1 = Route(
        name="N_CH1",
        exit_signal=CH1,
        sections=[nap],
        switches={
            sw1: "plus",
        },
        signal=N,
        maneuver_signals=[M1]
    )

    route_M2_M4 = Route(
        name="M2_M4",
        exit_signal=M4,
        sections=[ts1],
        switches={
            sw2: "plus",
            sw4: "minus"
        },
        signal=M2,
    )

    route_M2_M6 = Route(
        name="M2_M6",
        exit_signal=M6,
        sections=[],
        switches={
            sw2: "plus",
            sw4: "plus"
        },
        signal=M2,
    )

    route_M2_M8 = Route(
        name="M2_M8",
        exit_signal=M8,
        sections=[ts2],
        switches={
            sw2: "minus",
            sw6: "plus"
        },
        signal=M2,
    )

    route_M2_M10 = Route(
        name="M2_M10",
        exit_signal=M10,
        sections=[ts2, ts3],
        switches={
            sw2: "minus",
            sw6: "minus"
        },
        signal=M2,
    )

    route_N_CH2.conflicting_routes = ["N_CH1"]
    route_N_CH1.conflicting_routes = ["N_CH2"]
    route_M2_M4.conflicting_routes = ["M2_M6","M2_M8", "M2_M10"]
    route_M2_M6.conflicting_routes = ["M2_M4","M2_M8", "M2_M10"]
    route_M2_M8.conflicting_routes = ["M2_M4","M2_M6", "M2_M10"]
    route_M2_M10.conflicting_routes = ["M2_M4","M2_M6", "M2_M8"]

    plc.add_route(route_N_CH2)
    plc.add_route(route_N_CH1)
    plc.add_route(route_M2_M4)
    plc.add_route(route_M2_M6)
    plc.add_route(route_M2_M8)
    plc.add_route(route_M2_M10)

    return plc