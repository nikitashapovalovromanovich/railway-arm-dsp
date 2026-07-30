import asyncio
import websockets
import json

WS_URL = "ws://localhost:8765"

async def receiver(ws):
    try:
        async for message in ws:
            data = json.loads(message)
            print("\nSTATE UPDATE:")
            print(json.dumps(data, indent=2, ensure_ascii=False))

    except websockets.exceptions.ConnectionClosed:
        print("Соединение закрыто сервером")


async def sender(ws):
    try:
        while True:
            print("\nВыбери команду:")
            print("1 - MoveToPlus (SW1)")
            print("2 - MoveToMinus (SW1)")
            print("3 - set_route N_to_T2")
            print("4 - release_route N_to_T2")
            print("q - выход")

            cmd = await asyncio.to_thread(input, ">> ")

            if cmd == "1":
                print("Отправка команды...1")
                await ws.send(json.dumps({
                    "command": "call_method",
                    "device": "1VK",
                    "method": "MoveToPlus"
                }))

            elif cmd == "2":
                print("Отправка команды...2")
                await ws.send(json.dumps({
                    "command": "call_method",
                    "device": "1VK",
                    "method": "setnocontrol"
                }))

            elif cmd == "3":
                print("Отправка команды...3")
                await ws.send(json.dumps({
                    "command": "set_route",
                    "route": "M2_M4"
                }))

            elif cmd == "4":
                print("Отправка команды...4")
                await ws.send(json.dumps({
                    "command": "release_route",
                    "route": "M2_M4"
                }))

            elif cmd == "5":
                print("📤 Отправка команды...5")
                await ws.send(json.dumps({
                    "command": "set_route",
                    "route": "M2_M10"
                }))

            elif cmd == "6":
                print("Отправка команды...6")
                await ws.send(json.dumps({
                    "command": "release_route",
                    "route": "M2_M10"
                }))
            elif cmd == "7":
                print("Отправка команды...7")
                await ws.send(json.dumps({
                    "command": "call_method",
                    "device": "M4",
                    "method": "OpenShunting"
                }))

            elif cmd == "8":
                print("Отправка команды...8")
                await ws.send(json.dumps({
                    "command": "call_method",
                    "device": "M4",
                    "method": "OpenCallOn"
                }))

            elif cmd == "9":
                print("Отправка команды...9")
                await ws.send(json.dumps({
                    "command": "call_method",
                    "device": "6VK",
                    "method": "MoveToPlus"
                }))

            elif cmd == "10":
                print("Отправка команды...10")
                await ws.send(json.dumps({
                    "command": "call_method",
                    "device": "6VK",
                    "method": "MoveToMinus"
                }))

            elif cmd == "q":
                break
    except websockets.exceptions.ConnectionClosed:
        print("Нельзя отправить — соединение закрыто")


async def main():
    async with websockets.connect(WS_URL) as ws:
        print("🔌 Подключено к WebSocket")

        # параллельно слушаем и отправляем
        await asyncio.gather(
            receiver(ws),
            sender(ws)
        )


if __name__ == "__main__":
    asyncio.run(main())