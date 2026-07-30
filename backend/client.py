import asyncio
from asyncua import Client, ua
from logger import logger
import json

class SubscriptionHandler:
    def __init__(self, client):
        self.client = client

    def status_change_notification(self, status):
        print("Subscription status changed:", status)

    def datachange_notification(self, node, val, data):
        nodeid = node.nodeid
        key = (nodeid.NamespaceIndex, nodeid.Identifier)

        if key in self.client.node_to_name:
            obj, var = self.client.node_to_name[key]

            # проверка на изменение
            old_val = self.client.state.get(obj, {}).get(var)
            if old_val == val:
                return

            if obj not in self.client.state:
                self.client.state[obj] = {}

            self.client.state[obj][var] = val

            # отправка события
            asyncio.create_task(
                self.client.event_queue.put({
                    "object": obj,
                    "variable": var,
                    "value": val
                })
            )

            print(f"{obj}.{var} = {val}")
            logger.log(f"[SUB]{obj}.{var} = {val}")
        else:
            print(f"{nodeid} = {val}")



class OPCUAClient:
    def __init__(self, url):
        self.url = url
        self.client = Client(url)
        self.nodes = {}
        self.subscription = None
        self.node_to_name = {}
        self.state = {}
        self.event_queue = asyncio.Queue()
        self.connected = False

    async def connect(self):
        while True:
            try:
                await self.client.connect()
                self.connected = True
                logger.log("C[INFO]Подключено к серверу")
                break
            except Exception:
                logger.log("C[WARNING] Ожидание сервера...")
                await asyncio.sleep(1)

    async def monitor_connection(self):

        while True:

            try:
                # простой запрос к серверу
                await self.client.nodes.server_state.read_value()

                if not self.connected:
                    self.connected = True
                    logger.log("C[INFO] Связь восстановлена")

            except Exception:

                if self.connected:
                    self.connected = False
                    logger.log("C[ERROR] Потеря связи с OPC UA сервером")

                while True:

                    try:
                        logger.log("C[WARNING] Попытка переподключения...")

                        self.client = Client(self.url)

                        await self.client.connect()

                        await self.load_nodes()
                        await self.initialize_state()
                        await self.subscribe()

                        self.connected = True

                        logger.log("C[INFO] Переподключение выполнено")

                        break

                    except Exception:
                        await asyncio.sleep(5)

            await asyncio.sleep(2)

    async def disconnect(self):
        await self.client.disconnect()

    async def load_nodes(self):
        objects = await self.client.nodes.objects.get_children()

        self.nodes = {}
        self.node_to_name = {}  # один раз тут

        for obj in objects:
            obj_name = (await obj.read_browse_name()).Name

            if obj_name in ["Server"]:
                continue

            self.nodes[obj_name] = {
                "variables": {},
                "methods": {}
            }

            subnodes = await obj.get_children()

            for sub in subnodes:
                sub_name = await sub.read_browse_name()
                nodeid = sub.nodeid
                key = (nodeid.NamespaceIndex, nodeid.Identifier)
                node_class = await sub.read_node_class()

                if node_class.name == "Variable":
                    self.nodes[obj_name]["variables"][sub_name.Name] = sub
                    self.node_to_name[key] = (obj_name, sub_name.Name)

                elif node_class.name == "Method":
                    self.nodes[obj_name]["methods"][sub_name.Name] = sub

                print(f"LOAD: {key} -> {obj_name}.{sub_name.Name}")

    async def initialize_state(self):
        for key, (obj, var) in self.node_to_name.items():
            ns, ident = key

            # только твой namespace
            if ns != 2:
                continue

            node = self.client.get_node(f"ns={ns};i={ident}")

            try:
                val = await node.read_value()

                if obj not in self.state:
                    self.state[obj] = {}

                self.state[obj][var] = val

                print(f"INIT: {obj}.{var} = {val}")

            except Exception as e:
                print(f"ERROR reading {obj}.{var}: {e}")

    async def read_values(self):

        while True:
            for device, attrs in self.nodes.items():
                for name, node in attrs.items():
                    if "Move" in name:
                        continue

                    value = await node.read_value()
                    print(f"{device}.{name} = {value}")

            print("------")
            await asyncio.sleep(1)

    def save_snapshot(self):

        with open("archive.json", "w", encoding="utf-8") as f:
            json.dump(
                self.state,
                f,
                indent=4,
                ensure_ascii=False
            )

    async def archive_loop(self):

        while True:
            self.save_snapshot()

            await asyncio.sleep(10)

    async def call_method(self, device, method_name, *args):
        method_node = self.nodes[device]["methods"][method_name]
        obj = await method_node.get_parent()

        result = await obj.call_method(method_node, *args)

        if isinstance(result, list):
            success = result[0]
            message = result[1] if len(result) > 1 else ""
        else:
            success = result
            message = ""

        return success, message

    async def subscribe(self):
        handler = SubscriptionHandler(self)

        self.subscription = await self.client.create_subscription(
            500,  # ms
            handler
        )

        # подписываемся на переменные
        for key in self.node_to_name:
            ns, ident = key
            node = self.client.get_node(f"ns={ns};i={ident}")
            await self.subscription.subscribe_data_change(node)
        print("Подписка оформлена на все переменные")