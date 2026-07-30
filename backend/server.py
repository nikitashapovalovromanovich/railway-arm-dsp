# server.py
import asyncio
from asyncua import Server, ua
from logger import logger


class OPCUAServer:
    def __init__(self, plc):
        self.plc = plc
        self.server = Server()
        self.nodes = {}  # связь PLC ↔ OPC UA

    async def init(self):
        await self.server.init()
        self.server.set_endpoint("opc.tcp://0.0.0.0:4840/freeopcua/server/")

        uri = "http://example.org/railway"
        self.idx = await self.server.register_namespace(uri)

        objects = self.server.nodes.objects

        # устройства (стрелки, пути, сигналы)
        await self._create_nodes(objects)

        # PLC методы (маршруты)
        await self._add_plc_methods(objects)


    async def _create_nodes(self, objects):
        for device in self.plc.devices.values():
            obj = await objects.add_object(self.idx, device.id)

            self.nodes[device.id] = {}

            # переменные 
            for attr, value in vars(device).items():
                if attr.startswith("_"):
                    continue

                if isinstance(value, (bool, int, float)):
                    var = await obj.add_variable(self.idx, attr, value)

                    await var.write_value(value)
                    if attr in ["IsOpen"]:
                        await var.set_writable()

                    self.nodes[device.id][attr] = var

            # методы 
            await self._add_methods(obj, device)

    async def _add_plc_methods(self, objects):
        plc_obj = await objects.add_object(self.idx, "PLC")

        async def set_route(parent, route_name):
            if hasattr(route_name, "Value"):
                route_name = route_name.Value

            route_name = str(route_name)

            if route_name.startswith("LOG_"):
                log_message = route_name[4:]
                msg = f"[LOG] {log_message}"
                print(msg)
                logger.log(msg)
                return [ua.Variant(True, ua.VariantType.Boolean), ua.Variant("OK", ua.VariantType.String)]
            
            msg = f"[ROUTE] Setting: {route_name}"
            print(msg)
            logger.log(msg)
            print(f"[ROUTE] Available: {list(self.plc.routes.keys())}")

            success, message = self.plc.set_route(route_name)
            
            # Если маршрут не найден - возвращаем пустую строку
            if not success and ("не найден" in message or "not found" in message.lower()):
                message = ""

            return [
                ua.Variant(success, ua.VariantType.Boolean),
                ua.Variant(message, ua.VariantType.String)
            ]

        async def release_route(parent, route_name):
            if hasattr(route_name, "Value"):
                route_name = route_name.Value

            route_name = str(route_name)

            success, message = await self.plc.release_route(route_name)
            
            # Если маршрут не найден - возвращаем пустую строку
            if not success and ("не найден" in message or "not found" in message.lower()):
                message = ""

            return [
                ua.Variant(success, ua.VariantType.Boolean),
                ua.Variant(message, ua.VariantType.String)
            ]

        await plc_obj.add_method(
            self.idx,
            "set_route",
            set_route,
            [ua.VariantType.String],
            [ua.VariantType.Boolean, ua.VariantType.String]
        )

        await plc_obj.add_method(
            self.idx,
            "release_route",
            release_route,
            [ua.VariantType.String],
            [ua.VariantType.Boolean, ua.VariantType.String]
        )

    async def _add_methods(self, obj, device):
        EXPOSED_METHODS = [
            "MoveToPlus",
            "MoveToMinus",
            "SelectForRelease",
            "CancelSelection",
            "PressTrainRouteButton",
            "PressTrainCancelButton",
            "OpenShunting",
            "OpenCallOn",
            "CloseSignal",
            "setnocontrol"
        ]

        methods = [
            method for method in dir(device)
            if method in EXPOSED_METHODS
        ]

        for method_name in methods:
            method = getattr(device, method_name)

            async def callback(parent, *args, method=method):
                try:
                    if asyncio.iscoroutinefunction(method):
                        success, message = await method(*args)
                    else:
                        success, message = method(*args)

                    if success:
                        action_names = {
                            "MoveToPlus": "Switch -> PLUS",
                            "MoveToMinus": "Switch -> MINUS",
                            "OpenShunting": "Shunting signal OPEN",
                            "OpenCallOn": "Call-on signal OPEN",
                            "CloseSignal": "Signal CLOSED",
                            "setnocontrol": "No control",
                            "PressTrainRouteButton": "Route button PRESSED",
                            "PressTrainCancelButton": "Route button CANCELLED"
                        }
                        action = action_names.get(method.__name__, method.__name__)
                        msg = f"[ACTION] {action}"
                        print(msg)
                        logger.log(msg)

                    return [
                        ua.Variant(success, ua.VariantType.Boolean),
                        ua.Variant(message, ua.VariantType.String)
                    ]

                except Exception as e:
                    msg = f"[ERROR] Method error: {e}"
                    print(msg)
                    logger.log(msg)

                    return [
                        ua.Variant(False, ua.VariantType.Boolean),
                        ua.Variant(str(e), ua.VariantType.String)
                    ]

            await obj.add_method(
                self.idx,
                method_name,
                callback,
                [],
                [ua.VariantType.Boolean, ua.VariantType.String],
            )

    async def sync(self):
        for device in self.plc.devices.values():
            for attr, var in self.nodes[device.id].items():
                value = getattr(device, attr)
                if not hasattr(var, "_last") or var._last != value:
                    await var.write_value(value)
                    var._last = value

    async def run(self):
        async with self.server:
            await self.sync()
            while True:
                await self.sync()
                await asyncio.sleep(0.1)