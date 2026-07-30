import asyncio
from client import OPCUAClient
from ws_server import WebSocketServer
from logger import logger
from log_window import LogWindow
import threading

def start_log_window():

    window = LogWindow()

    logger.subscribe(window.append_log)

    window.run()


async def main():

    threading.Thread(
        target=start_log_window,
        daemon=True
    ).start()

    client = OPCUAClient("opc.tcp://localhost:4840/freeopcua/server/")

    await client.connect()
    await client.load_nodes()
    await client.initialize_state()
    await client.subscribe()

    asyncio.create_task(
        client.monitor_connection()
    )

    asyncio.create_task(
        client.archive_loop()
    )

    logger.log("CM[INFO] Клиент запущен")
    print("Клиент запущен 🚀")

    ws = WebSocketServer(client)

    try:
        await ws.run()
    finally:
        # ws.run() уже вызвал broadcast_shutdown() через свой finally.
        # Здесь только отключаем OPC UA клиент.
        try:
            await client.disconnect()
        except Exception:
            pass

asyncio.run(main())