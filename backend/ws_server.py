
import asyncio
import json
import os
import sys
import uuid
import websockets
from logger import logger


class WebSocketServer:
    def __init__(self, opc_client):
        self.client = opc_client
        self.clients = set()
        # Уникальный ID сессии — генерируется один раз при запуске сервера.
        # Клиент сравнивает его с сохранённым: если разные — сервер был перезапущен,
        # схему восстанавливать не нужно.
        self.session_id = str(uuid.uuid4())
        print(f"[WS] Сессия сервера: {self.session_id}")
        
        # Удаляем файл состояния при старте сервера
        try:
            state_file = "ui_state_backup.json"
            if os.path.exists(state_file):
                os.remove(state_file)
                print(f"[WS] Удалён файл состояния при старте сервера: {state_file}")
        except Exception as e:
            print(f"[WS] Не удалось удалить файл состояния: {e}")

    async def handler(self, websocket):
        msg = "[WS] Client connected"
        print(msg)
        logger.log(msg)
        self.clients.add(websocket)

        try:
            await websocket.send(json.dumps({
                "type": "init",
                "data": self.client.state,
                "session_id": self.session_id   # <-- передаём ID сессии клиенту
            }))

            async for message in websocket:
                data = json.loads(message)
                await self.handle_command(websocket, data)

        except Exception as e:
            msg = f"[WS] Client error: {e}"
            print(msg)
            logger.log(msg)

        finally:
            self.clients.discard(websocket)
            msg = "[WS] Client disconnected"
            print(msg)
            logger.log(msg)

    async def handle_command(self, ws, data):
        cmd = data.get("command")

        try:
            if cmd == "get_full_state":
                # Отправляем полное состояние клиенту
                await ws.send(json.dumps({
                    "type": "init",
                    "data": self.client.state
                }))
                success, message = True, "Полное состояние отправлено"
                logger.log("[WS] Полное состояние отправлено клиенту")
                
            elif cmd == "set_route":
                route_name = data.get("route")
                
                if route_name and route_name.startswith("LOG_"):
                    pass
                else:
                    print(f"[ROUTE] Setting: {route_name}")
                    logger.log(f"[ROUTE] Setting: {route_name}")
                
                success, message = await self.client.call_method(
                    "PLC", "set_route", route_name
                )
                
                # Если маршрут не найден - возвращаем пустую строку
                if not success and ("не найден" in message or "not found" in message.lower()):
                    message = ""

            elif cmd == "release_route":
                route_name = data.get("route")
                print(f"[ROUTE] Releasing: {route_name}")
                logger.log(f"[ROUTE] Releasing: {route_name}")
                
                success, message = await self.client.call_method(
                    "PLC", "release_route", route_name
                )
                
                # Если маршрут не найден - возвращаем пустую строку
                if not success and ("не найден" in message or "not found" in message.lower()):
                    message = ""

            elif cmd == "call_method":
                device = data.get("device")
                method = data.get("method")
                
                if method == "log":
                    pass
                else:
                    action_map = {
                        "MoveToPlus": "[ACTION] Switch to PLUS",
                        "MoveToMinus": "[ACTION] Switch to MINUS",
                        "setnocontrol": "[ACTION] No control",
                        "OpenShunting": "[ACTION] Open shunting",
                        "OpenCallOn": "[ACTION] Open call-on",
                        "CloseSignal": "[ACTION] Close signal",
                        "PressTrainRouteButton": "[ACTION] Press route button",
                        "PressTrainCancelButton": "[ACTION] Cancel route button"
                    }
                    action = action_map.get(method, method)
                    print(f"[CMD] {action} on {device}")
                    logger.log(f"[CMD] {action} on {device}")
                
                success, message = await self.client.call_method(device, method)

            else:
                success, message = False, "Unknown command"

        except Exception as e:
            success, message = False, str(e)
            print(f"[ERROR] {e}")
            logger.log(f"[ERROR] {e}")

        response = {
            "type": "ack",
            "command": cmd,
            "success": success,
            "message": message if success else f"[ERROR] {message}",
            "route": data.get("route") if cmd in ["set_route", "release_route"] else None
        }

        await ws.send(json.dumps(response, ensure_ascii=False))

    async def event_broadcaster(self):
        while True:
            event = await self.client.event_queue.get()

            obj = event.get("object")
            var = event.get("variable")
            value = event.get("value")
            
            if var == "SensorPlus":
                msg = f"[STATE] {obj} -> PLUS" if value else f"[STATE] {obj} -> NOT PLUS"
            elif var == "SensorMinus":
                msg = f"[STATE] {obj} -> MINUS" if value else f"[STATE] {obj} -> NOT MINUS"
            elif var == "IsMoving":
                msg = f"[STATE] {obj} -> MOVING" if value else f"[STATE] {obj} -> STOPPED"
            elif var == "IsOpen":
                if obj.startswith("M"):
                    msg = f"[STATE] {obj} -> OPEN" if value else f"[STATE] {obj} -> CLOSED"
                else:
                    msg = f"[STATE] {obj} -> OPEN" if value else f"[STATE] {obj} -> CLOSED"
            elif var == "NoControl":
                msg = f"[STATE] {obj} -> NO CONTROL" if value else f"[STATE] {obj} -> CONTROL OK"
            else:
                if var not in ["IsLocked", "IsOccupied", "IsRouteSelected", "IsStop", "IsShuntingActive", 
                              "IsCallOnActive", "WhiteActive", "BlueActive", "IsSelectedForRelease", 
                              "prev_occupied", "SignalDelay", "MovementTime"]:
                    msg = f"[STATE] {obj}.{var} = {value}"
                else:
                    msg = None
            
            if msg:
                print(msg)
                logger.log(msg)

            message = json.dumps({
                "type": "update",
                "data": event
            })

            dead_clients = set()

            for ws in list(self.clients):
                try:
                    await ws.send(message)
                except:
                    dead_clients.add(ws)

            self.clients -= dead_clients

    async def broadcast_shutdown(self):
      
        if not self.clients:
            return
        msg = json.dumps({"type": "server_shutdown"})
        dead = set()
        for ws in list(self.clients):
            try:
                await ws.send(msg)
            except Exception:
                dead.add(ws)
        self.clients -= dead
        print("[WS] Сигнал server_shutdown разослан клиентам")
        logger.log("[WS] Сигнал server_shutdown разослан клиентам")

    async def run(self):
        server = await websockets.serve(
            self.handler,
            "0.0.0.0",
            8765,
            ping_interval=None
        )

        msg = "[WS] Server started"
        print(msg)
        logger.log(msg)

        try:
            await self.event_broadcaster()
        finally:
            # При любом завершении — уведомляем клиентов и закрываем сервер
            await self.broadcast_shutdown()
            server.close()
            await server.wait_closed()
            msg = "[WS] Server stopped"
            print(msg)
            logger.log(msg)